"""Validate and safely fix Shopify product CSVs."""

from __future__ import annotations

import csv
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

REQUIRED_COLUMNS = ("Handle", "Title")
BOOLEAN_COLUMNS = ("Published", "Variant Requires Shipping", "Variant Taxable", "Gift Card")
PRICE_COLUMNS = ("Variant Price", "Variant Compare At Price", "Cost per item")
IMAGE_COLUMNS = ("Image Src", "Variant Image")
OPTION_COLUMNS = [(f"Option{i} Name", f"Option{i} Value") for i in (1, 2, 3)]
STATUS_VALUES = ("active", "draft", "archived")
UNTOUCHED_COLUMNS = {"Body (HTML)"}  # merchant HTML is never modified
TRUE_WORDS = {"true", "yes", "y", "1", "t"}
FALSE_WORDS = {"false", "no", "n", "0", "f"}
INTEGER_RE = re.compile(r"^-?\d+$")

ERROR, WARNING = "error", "warning"


@dataclass(frozen=True)
class Issue:
    row: int | None  # spreadsheet row number (header is row 1)
    column: str | None
    code: str
    severity: str
    message: str


def read_csv(path: str | Path) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = [{col: row.get(col) or "" for col in header} for row in reader]
    return header, rows


def write_csv(path: str | Path, header: list[str], rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def is_price(value: str) -> bool:
    try:
        number = Decimal(value)
    except InvalidOperation:
        return False
    return number.is_finite() and number >= 0


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and "." in parsed.netloc and " " not in value


def is_variant_row(row: dict[str, str]) -> bool:
    """Image-only rows carry just Handle + image columns; variant rows carry variant data."""
    keys = [value for _, value in OPTION_COLUMNS] + ["Variant SKU", "Variant Price"]
    return any(row.get(key, "").strip() for key in keys)


def normalize_boolean(value: str) -> str | None:
    word = value.strip().lower()
    if word in TRUE_WORDS:
        return "TRUE"
    if word in FALSE_WORDS:
        return "FALSE"
    return None


def group_by_handle(rows: list[dict[str, str]]) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = {}
    for i, row in enumerate(rows):
        handle = row["Handle"].strip()
        if handle:
            groups.setdefault(handle, []).append(i)
    return groups


def validate(header: list[str], rows: list[dict[str, str]]) -> list[Issue]:
    issues: list[Issue] = []

    def add(row, column, code, message, severity=ERROR):
        issues.append(Issue(row, column, code, severity, message))

    missing = [col for col in REQUIRED_COLUMNS if col not in header]
    for col in missing:
        add(None, col, "missing-column", f"Required column '{col}' is missing")
    if missing:
        return issues

    seen_rows: dict[tuple[str, ...], int] = {}
    duplicates: set[int] = set()
    seen_skus: dict[str, int] = {}
    first_row_of: dict[str, int] = {}
    previous_handle = None

    for i, row in enumerate(rows):
        n = i + 2
        key = tuple(row.values())
        if key in seen_rows:
            add(n, None, "duplicate-row", f"Exact duplicate of row {seen_rows[key]}", WARNING)
            duplicates.add(i)
            continue
        seen_rows[key] = n

        for col, value in row.items():
            if col not in UNTOUCHED_COLUMNS and value != value.strip():
                add(n, col, "whitespace", "Leading/trailing whitespace", WARNING)

        handle = row["Handle"].strip()
        if not handle:
            add(n, "Handle", "missing-handle", "Row has no Handle")
        else:
            if handle != slugify(handle):
                add(
                    n,
                    "Handle",
                    "invalid-handle",
                    f"Handle '{handle}' is not URL-safe (expected '{slugify(handle)}')",
                    WARNING,
                )
            if handle in first_row_of and handle != previous_handle:
                add(
                    n,
                    "Handle",
                    "duplicate-handle",
                    f"Handle '{handle}' was already used at row {first_row_of[handle]}; "
                    "rows for one product must be contiguous",
                )
            first_row_of.setdefault(handle, n)
        previous_handle = handle

        for col in PRICE_COLUMNS:
            value = row.get(col, "").strip()
            if value and not is_price(value):
                add(n, col, "invalid-price", f"'{value}' is not a valid non-negative number")
        price = row.get("Variant Price", "").strip()
        compare = row.get("Variant Compare At Price", "").strip()
        if is_price(price) and is_price(compare) and Decimal(compare) < Decimal(price):
            add(
                n,
                "Variant Compare At Price",
                "compare-at-below-price",
                f"Compare-at price {compare} is lower than price {price}",
                WARNING,
            )

        qty = row.get("Variant Inventory Qty", "").strip()
        if qty and not INTEGER_RE.match(qty):
            add(n, "Variant Inventory Qty", "invalid-inventory", f"'{qty}' is not a whole number")

        for col in IMAGE_COLUMNS:
            value = row.get(col, "").strip()
            if value and not is_url(value):
                add(n, col, "invalid-image-url", f"'{value}' is not an http(s) URL")

        for col in BOOLEAN_COLUMNS:
            value = row.get(col, "").strip()
            if value and value not in ("TRUE", "FALSE"):
                fixable = normalize_boolean(value) is not None
                add(
                    n,
                    col,
                    "invalid-boolean",
                    f"'{value}' should be TRUE or FALSE",
                    WARNING if fixable else ERROR,
                )

        status = row.get("Status", "").strip()
        if status and status not in STATUS_VALUES:
            fixable = status.lower() in STATUS_VALUES
            add(
                n,
                "Status",
                "invalid-status",
                f"'{status}' should be one of {', '.join(STATUS_VALUES)}",
                WARNING if fixable else ERROR,
            )

        sku = row.get("Variant SKU", "").strip()
        if sku in seen_skus:
            add(n, "Variant SKU", "duplicate-sku", f"SKU '{sku}' also used at row {seen_skus[sku]}")
        elif sku:
            seen_skus[sku] = n

    for handle, indexes in group_by_handle(rows).items():
        indexes = [i for i in indexes if i not in duplicates]
        issues.extend(_validate_product(handle, indexes, rows))
    return sorted(issues, key=lambda issue: (issue.row or 0, issue.column or ""))


def _validate_product(handle: str, indexes: list[int], rows: list[dict[str, str]]) -> list[Issue]:
    issues: list[Issue] = []

    def add(n, column, code, message, severity=ERROR):
        issues.append(Issue(n, column, code, severity, message))

    first = rows[indexes[0]]
    if not first["Title"].strip():
        add(indexes[0] + 2, "Title", "missing-title", f"First row of '{handle}' has no Title", ERROR)
    for i in indexes[1:]:
        if rows[i]["Title"].strip():
            add(
                i + 2,
                "Title",
                "title-not-first-row",
                "Title belongs only on the first row of a product",
                WARNING,
            )

    option_names = [first.get(name, "").strip() for name, _ in OPTION_COLUMNS]
    seen_combos: dict[tuple[str, ...], int] = {}
    for i in indexes:
        row, n = rows[i], i + 2
        if not is_variant_row(row):
            continue
        for (name_col, value_col), name in zip(OPTION_COLUMNS, option_names, strict=True):
            value = row.get(value_col, "").strip()
            row_name = row.get(name_col, "").strip()
            if name and not value:
                add(
                    n,
                    value_col,
                    "option-value-missing",
                    f"Product defines option '{name}' but this variant has no value",
                    ERROR,
                )
            if value and not name:
                add(
                    n,
                    name_col,
                    "option-name-missing",
                    f"Value '{value}' has no option name on the product's first row",
                    ERROR,
                )
            if i != indexes[0] and row_name and row_name != name:
                add(
                    n,
                    name_col,
                    "option-name-mismatch",
                    f"Option name '{row_name}' differs from first row '{name}'",
                    WARNING,
                )
        combo = tuple(row.get(value_col, "").strip().lower() for _, value_col in OPTION_COLUMNS)
        if combo in seen_combos:
            add(
                n,
                None,
                "duplicate-variant",
                f"Same option values as row {seen_combos[combo]} in '{handle}'",
                ERROR,
            )
        else:
            seen_combos[combo] = n
    return issues


def fix(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], Counter]:
    """Apply only fixes that cannot change meaning. Returns cleaned rows and a fix tally."""
    fixes: Counter = Counter()
    cleaned = []
    for row in rows:
        new = {}
        for col, value in row.items():
            if col not in UNTOUCHED_COLUMNS and value != value.strip():
                value = value.strip()
                fixes["trimmed whitespace"] += 1
            new[col] = value
        for col in BOOLEAN_COLUMNS:
            normalized = normalize_boolean(new.get(col, "")) if new.get(col) else None
            if normalized and normalized != new[col]:
                new[col] = normalized
                fixes["normalized booleans"] += 1
        status = new.get("Status", "")
        if status.lower() in STATUS_VALUES and status != status.lower():
            new["Status"] = status.lower()
            fixes["normalized status"] += 1
        handle = new.get("Handle", "")
        if handle and slugify(handle) and slugify(handle) != handle:
            new["Handle"] = slugify(handle)
            fixes["slugified handles"] += 1
        cleaned.append(new)

    unique, seen = [], set()
    for row in cleaned:
        key = tuple(row.values())
        if key in seen:
            fixes["removed duplicate rows"] += 1
            continue
        seen.add(key)
        unique.append(row)

    if unique and "Title" in unique[0]:
        for indexes in group_by_handle(unique).values():
            if indexes[-1] - indexes[0] + 1 != len(indexes):
                continue  # split handle = likely two products; leave titles for a human
            first = unique[indexes[0]]
            for i in indexes[1:]:
                title = unique[i]["Title"]
                if title and not first["Title"]:
                    first["Title"] = title
                    fixes["moved Title to first row"] += 1
                elif title:
                    fixes["cleared Title on variant rows"] += 1
                unique[i]["Title"] = ""
    return unique, fixes
