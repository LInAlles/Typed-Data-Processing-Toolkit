from pathlib import Path
import pytest

from app.cli import main
from app.pipeline import process_records


def test_process_records_separates_clean_and_invalid() -> None:
    rows = [
        {"order_id": "1", "customer": "Amina", "amount": "100", "status": "paid"},
        {"order_id": "2", "customer": "Tunde", "amount": "50", "status": "paid"},
        {"order_id": "bad", "customer": "Kemi", "amount": "20", "status": "paid"},
        {"order_id": "4", "customer": "Zainab", "amount": "-5", "status": "paid"},
    ]
    clean, invalid, summary = process_records(rows, tax_rate=0.1, batch_size=2)

    assert len(clean) == 2
    assert clean[0].taxed_amount == 110.0
    assert clean[0].running_total == 110.0
    assert clean[1].taxed_amount == 55.0
    assert clean[1].running_total == 165.0

    assert len(invalid) == 2
    assert {item.reason for item in invalid} == {"invalid_order_id", "non_positive_amount"}
    assert summary.total_seen == 4
    assert summary.final_running_total == 165.0


def test_negative_tax_rate_raises_value_error() -> None:
    with pytest.raises(ValueError):
        list(process_records([], tax_rate=-0.05))


def test_cli_generates_clean_invalid_and_report_files(tmp_path: Path) -> None:
    csv_file = tmp_path / "orders.csv"
    csv_file.write_text(
        "order_id,customer,amount,status\n10,Ngozi,200.0,paid\n11,Sam,bad,paid\n",
        encoding="utf-8",
    )
    clean_out = tmp_path / "clean.json"
    invalid_out = tmp_path / "invalid.json"
    report_out = tmp_path / "report.md"

    exit_code = main(
        [
            "--input",
            str(csv_file),
            "--clean-out",
            str(clean_out),
            "--invalid-out",
            str(invalid_out),
            "--report-out",
            str(report_out),
        ]
    )
    assert exit_code == 0
    assert clean_out.exists() and "Ngozi" in clean_out.read_text(encoding="utf-8")
    assert invalid_out.exists() and "invalid_amount" in invalid_out.read_text(encoding="utf-8")
    assert report_out.exists() and "Clean records: 1" in report_out.read_text(encoding="utf-8")
