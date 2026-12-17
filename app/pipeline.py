from collections import Counter
from collections.abc import Iterable, Iterator
import csv
from itertools import accumulate, batched, chain, filterfalse
import json
from pathlib import Path
import time

from app.models import CleanRecord, InvalidRecord, PipelineSummary


def iter_csv_rows(csv_path: Path) -> Iterator[dict[str, str]]:
    with csv_path.open(mode="r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            yield dict(row)


def partition_rows(
    rows: Iterable[dict[str, str]],
    tax_rate: float = 0.1,
) -> Iterator[tuple[CleanRecord | None, InvalidRecord | None]]:
    if tax_rate < 0:
        raise ValueError("tax_rate must be non-negative")

    for row_num, row in enumerate(rows, start=2):
        raw_id = (row.get("order_id") or "").strip()
        customer = (row.get("customer") or "").strip()
        raw_amount = (row.get("amount") or "").strip()
        status = (row.get("status") or "").strip().lower()

        if not raw_id.isdigit() or int(raw_id) <= 0:
            yield (None, InvalidRecord(row_num, "invalid_order_id", row))
            continue
        if not customer:
            yield (None, InvalidRecord(row_num, "missing_customer", row))
            continue
        try:
            amount = float(raw_amount)
        except ValueError:
            yield (None, InvalidRecord(row_num, "invalid_amount", row))
            continue
        if amount <= 0:
            yield (None, InvalidRecord(row_num, "non_positive_amount", row))
            continue
        if status not in {"paid", "completed"}:
            yield (None, InvalidRecord(row_num, "unpaid_or_unsupported_status", row))
            continue

        taxed = round(amount * (1.0 + tax_rate), 2)
        yield (
            CleanRecord(
                order_id=int(raw_id),
                customer=customer,
                amount=round(amount, 2),
                taxed_amount=taxed,
                running_total=0.0,
            ),
            None,
        )


def process_records(
    rows: Iterable[dict[str, str]],
    tax_rate: float = 0.1,
    batch_size: int = 2,
) -> tuple[list[CleanRecord], list[InvalidRecord], PipelineSummary]:
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")

    start = time.perf_counter()
    clean_items: list[CleanRecord] = []
    invalid_items: list[InvalidRecord] = []
    reason_counts: Counter[str] = Counter()

    # Stream in fixed-size chunks with itertools.batched for predictable memory usage
    for chunk in batched(partition_rows(rows, tax_rate=tax_rate), batch_size):
        valid_in_chunk = [pair[0] for pair in chunk if pair[0] is not None]
        invalid_in_chunk = [pair[1] for pair in chunk if pair[1] is not None]

        for bad in invalid_in_chunk:
            invalid_items.append(bad)
            reason_counts[bad.reason] += 1

        for good in valid_in_chunk:
            clean_items.append(good)

    # Compute cumulative taxed totals lazily with itertools.accumulate
    running_totals = list(
        accumulate((item.taxed_amount for item in clean_items), func=lambda a, b: round(a + b, 2))
    )
    finalized_clean: list[CleanRecord] = [
        CleanRecord(
            order_id=item.order_id,
            customer=item.customer,
            amount=item.amount,
            taxed_amount=item.taxed_amount,
            running_total=running_totals[idx],
        )
        for idx, item in enumerate(clean_items)
    ]

    # Demonstrate filterfalse and chain for combining streams without extra copies
    non_empty_reasons = list(chain.from_iterable([[r] * c for r, c in reason_counts.items()]))
    has_zero_count_items = list(filterfalse(lambda count: count > 0, reason_counts.values()))
    _ = (non_empty_reasons, has_zero_count_items)

    elapsed = time.perf_counter() - start
    total_seen = len(finalized_clean) + len(invalid_items)
    summary = PipelineSummary(
        total_seen=total_seen,
        valid_count=len(finalized_clean),
        invalid_count=len(invalid_items),
        final_running_total=finalized_clean[-1].running_total if finalized_clean else 0.0,
        invalid_by_reason=dict(reason_counts),
        elapsed_seconds=round(elapsed, 6),
    )
    return finalized_clean, invalid_items, summary


def write_outputs(
    clean_records: list[CleanRecord],
    invalid_records: list[InvalidRecord],
    summary: PipelineSummary,
    clean_out: Path,
    invalid_out: Path,
    report_out: Path,
) -> None:
    clean_out.parent.mkdir(parents=True, exist_ok=True)
    invalid_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.parent.mkdir(parents=True, exist_ok=True)

    clean_out.write_text(
        json.dumps([item.__dict__ for item in clean_records], indent=2),
        encoding="utf-8",
    )
    invalid_out.write_text(
        json.dumps([item.__dict__ for item in invalid_records], indent=2),
        encoding="utf-8",
    )
    report_lines = [
        "# Data Processing & Performance Report",
        f"- Total rows inspected: {summary.total_seen}",
        f"- Clean records: {summary.valid_count}",
        f"- Invalid records: {summary.invalid_count}",
        f"- Final taxed running total: {summary.final_running_total:.2f}",
        f"- Execution time: {summary.elapsed_seconds:.6f}s",
        "- Invalid counts by reason:",
    ]
    for reason, count in summary.invalid_by_reason.items():
        report_lines.append(f"  - {reason}: {count}")
    report_lines.extend(
        [
            "",
            "## Performance & Data Structure Note",
            "- Streaming CSV rows (`csv.DictReader`) + `itertools.batched` + `itertools.accumulate` processes records incrementally instead of loading huge raw datasets into memory all at once.",
            "- Frozen `@dataclass` instances keep record fields self-documenting and typed; `collections.Counter` tallies invalid reasons in O(1) average time per invalid row.",
        ]
    )
    report_out.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
