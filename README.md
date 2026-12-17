# Typed Data Processing Toolkit

A typed CLI data processing pipeline built with Python `dataclasses`, generators, `itertools`, and `collections`.

# Features
- Streaming & Batching: Reads CSV rows lazily and chunks records using `itertools.batched`.
- Validation & Partitioning: Separates valid orders into `CleanRecord` and bad rows into `InvalidRecord` with reason codes.
- Running Totals: Computes cumulative taxed amounts via `itertools.accumulate`.
- Outputs & Report: Writes `output/clean.json`, `output/invalid.json`, and `output/report.md` (including a performance and data-structure rationale).

## How to Run
python -m app.cli --input data/sample_records.csv
python -m pytest -v

## Data Structure & Performance Rationale
- Generators + `itertools.batched` / `accumulate`:** Avoids materializing large datasets all at once and computes running totals in a single pass.
- Frozen `@dataclass`: Enforces clear typed fields and prevents accidental mutation after validation.
- `collections.Counter`: Aggregates invalid-row reasons cleanly in O(1) average update time per invalid row.
