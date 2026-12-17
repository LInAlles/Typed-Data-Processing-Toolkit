# Data Processing & Performance Report
- Total rows inspected: 6
- Clean records: 3
- Invalid records: 3
- Final taxed running total: 440.55
- Execution time: 0.001124s
- Invalid counts by reason:
  - non_positive_amount: 1
  - invalid_amount: 1
  - unpaid_or_unsupported_status: 1

## Performance & Data Structure Note
- Streaming CSV rows (`csv.DictReader`) + `itertools.batched` + `itertools.accumulate` processes records incrementally instead of loading huge raw datasets into memory all at once.
- Frozen `@dataclass` instances keep record fields self-documenting and typed; `collections.Counter` tallies invalid reasons in O(1) average time per invalid row.
