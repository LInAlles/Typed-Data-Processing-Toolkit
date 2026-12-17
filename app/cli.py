import argparse
from pathlib import Path
import sys

from app.pipeline import iter_csv_rows, process_records, write_outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Typed Data Processing Toolkit: validate, transform, and report CSV records."
    )
    parser.add_argument("--input", type=Path, default=Path("data/sample_records.csv"), help="Input CSV file path")
    parser.add_argument("--clean-out", type=Path, default=Path("output/clean.json"), help="Clean JSON output path")
    parser.add_argument("--invalid-out", type=Path, default=Path("output/invalid.json"), help="Invalid JSON output path")
    parser.add_argument("--report-out", type=Path, default=Path("output/report.md"), help="Summary report path")
    parser.add_argument("--tax-rate", type=float, default=0.1, help="Tax rate as decimal (e.g., 0.1 for 10%)")
    parser.add_argument("--batch-size", type=int, default=2, help="Batch size for itertools.batched")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.input.exists():
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        return 1

    rows = iter_csv_rows(args.input)
    clean_records, invalid_records, summary = process_records(
        rows,
        tax_rate=args.tax_rate,
        batch_size=args.batch_size,
    )
    write_outputs(
        clean_records=clean_records,
        invalid_records=invalid_records,
        summary=summary,
        clean_out=args.clean_out,
        invalid_out=args.invalid_out,
        report_out=args.report_out,
    )
    print(
        f"Done: {summary.valid_count} clean, {summary.invalid_count} invalid "
        f"(total={summary.final_running_total:.2f}, time={summary.elapsed_seconds:.6f}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
