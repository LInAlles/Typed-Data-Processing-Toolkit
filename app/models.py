from dataclasses import dataclass


@dataclass(frozen=True)
class CleanRecord:
    order_id: int
    customer: str
    amount: float
    taxed_amount: float
    running_total: float


@dataclass(frozen=True)
class InvalidRecord:
    row_number: int
    reason: str
    raw_row: dict[str, str]


@dataclass(frozen=True)
class PipelineSummary:
    total_seen: int
    valid_count: int
    invalid_count: int
    final_running_total: float
    invalid_by_reason: dict[str, int]
    elapsed_seconds: float
