"""Command-line entry point: shopify-csv-cleaner products.csv [--fix]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import ERROR, fix, group_by_handle, read_csv, validate, write_csv
from .report import Result, to_json, to_markdown, to_text


def run(source: Path, do_fix: bool = False, output: Path | None = None) -> Result:
    header, rows = read_csv(source)
    issues = validate(header, rows)
    products = len(group_by_handle(rows)) if "Handle" in header else 0
    result = Result(str(source), len(rows), products, issues)
    if do_fix and "Handle" in header:
        output = output or source.with_name(f"{source.stem}.cleaned.csv")
        cleaned, result.fixes = fix(rows)
        write_csv(output, header, cleaned)
        result.remaining = validate(header, cleaned)
        result.output = str(output)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shopify-csv-cleaner",
        description="Validate a Shopify product CSV and optionally write a cleaned copy.",
    )
    parser.add_argument("csv", type=Path, help="Shopify product CSV to check")
    parser.add_argument("--fix", action="store_true", help="apply safe fixes and write a cleaned CSV")
    parser.add_argument("-o", "--output", type=Path, help="cleaned CSV path (default: <name>.cleaned.csv)")
    parser.add_argument("--json", type=Path, metavar="PATH", help="also write the report as JSON")
    parser.add_argument("--markdown", type=Path, metavar="PATH", help="also write the report as Markdown")
    args = parser.parse_args(argv)

    if not args.csv.is_file():
        parser.error(f"file not found: {args.csv}")
    result = run(args.csv, args.fix, args.output)
    print(to_text(result))
    if args.json:
        args.json.write_text(to_json(result), encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(to_markdown(result), encoding="utf-8")
    return 1 if any(i.severity == ERROR for i in result.final_issues) else 0


if __name__ == "__main__":
    sys.exit(main())
