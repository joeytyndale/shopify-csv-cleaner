import json
from pathlib import Path

from shopify_csv_cleaner.cli import main
from shopify_csv_cleaner.core import read_csv

EXAMPLE = Path(__file__).parent.parent / "examples" / "messy_products.csv"


def test_report_only_exits_nonzero_on_errors(capsys):
    assert main([str(EXAMPLE)]) == 1
    out = capsys.readouterr().out
    assert "Errors: 10" in out and "duplicate-sku" in out


def test_fix_writes_cleaned_csv_and_reports(tmp_path, capsys):
    out_csv, out_json, out_md = tmp_path / "clean.csv", tmp_path / "r.json", tmp_path / "r.md"
    main([str(EXAMPLE), "--fix", "-o", str(out_csv), "--json", str(out_json), "--markdown", str(out_md)])
    _, cleaned = read_csv(out_csv)
    assert len(cleaned) == 12
    report = json.loads(out_json.read_text())
    assert report["fixes"]["removed duplicate rows"] == 1
    assert {i["code"] for i in report["remaining"]} >= {"duplicate-sku", "invalid-price"}
    assert out_md.read_text().startswith("# Shopify CSV report")


def test_checked_in_cleaned_example_is_current(tmp_path):
    out_csv = tmp_path / "clean.csv"
    main([str(EXAMPLE), "--fix", "-o", str(out_csv)])
    assert out_csv.read_text() == (EXAMPLE.parent / "cleaned_products.csv").read_text()


def test_clean_file_exits_zero(tmp_path):
    path = tmp_path / "ok.csv"
    path.write_text("Handle,Title,Variant Price\nmug,Mug,9.50\n")
    assert main([str(path)]) == 0
