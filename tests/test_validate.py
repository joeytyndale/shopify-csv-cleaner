import pytest
from conftest import HEADER, make_row

from shopify_csv_cleaner.core import validate


def codes(rows, header=HEADER):
    return {issue.code for issue in validate(header, rows)}


def test_valid_file_has_no_issues(rows):
    assert validate(HEADER, rows) == []


def test_missing_required_column(rows):
    header = [col for col in HEADER if col != "Title"]
    assert codes(rows, header) == {"missing-column"}


def test_missing_handle(rows):
    rows[1]["Handle"] = ""
    assert "missing-handle" in codes(rows)


def test_invalid_handle(rows):
    for row in rows:
        row["Handle"] = "Classic Tee!"
    assert "invalid-handle" in codes(rows)


def test_duplicate_handle_when_not_contiguous(rows):
    rows.append(make_row(Handle="mug", Title="Mug", Variant_SKU="MUG"))
    rows.append(make_row(Handle="tee", Title="Another Tee", Variant_SKU="TEE-2"))
    assert "duplicate-handle" in codes(rows)


def test_missing_title_on_first_row(rows):
    rows[0]["Title"] = ""
    assert "missing-title" in codes(rows)


def test_title_on_variant_row(rows):
    rows[1]["Title"] = "Tee"
    assert "title-not-first-row" in codes(rows)


def test_option_value_missing(rows):
    rows[1]["Option1 Value"] = ""
    assert "option-value-missing" in codes(rows)


def test_option_name_missing(rows):
    rows[0]["Option2 Value"] = "Red"
    assert "option-name-missing" in codes(rows)


def test_option_name_mismatch(rows):
    rows[1]["Option1 Name"] = "Colour"
    assert "option-name-mismatch" in codes(rows)


def test_duplicate_variant(rows):
    rows[1]["Option1 Value"] = "s"
    assert "duplicate-variant" in codes(rows)


def test_image_only_rows_are_not_variants(rows):
    rows.append(make_row(Handle="tee", Image_Src="https://cdn.shopify.com/tee-2.jpg"))
    assert validate(HEADER, rows) == []


@pytest.mark.parametrize("value", ["$10", "ten", "-1", "NaN", "1,99"])
def test_invalid_price(rows, value):
    rows[0]["Variant Price"] = value
    assert "invalid-price" in codes(rows)


def test_invalid_compare_at_price(rows):
    rows[0]["Variant Compare At Price"] = "abc"
    assert "invalid-price" in codes(rows)


def test_compare_at_below_price(rows):
    rows[0]["Variant Compare At Price"] = "5.00"
    assert "compare-at-below-price" in codes(rows)


@pytest.mark.parametrize("value", ["lots", "1.5", "3 units"])
def test_invalid_inventory(rows, value):
    rows[0]["Variant Inventory Qty"] = value
    assert "invalid-inventory" in codes(rows)


def test_negative_inventory_is_allowed(rows):
    rows[0]["Variant Inventory Qty"] = "-2"
    assert validate(HEADER, rows) == []


@pytest.mark.parametrize(
    "value", ["tee.jpg", "ftp://x.com/a.jpg", "https://cdn/a.jpg", "https://a.com/a b.jpg"]
)
def test_invalid_image_url(rows, value):
    rows[0]["Image Src"] = value
    assert "invalid-image-url" in codes(rows)


def test_duplicate_sku(rows):
    rows[1]["Variant SKU"] = "TEE-S"
    assert "duplicate-sku" in codes(rows)


def test_duplicate_row_is_reported_once(rows):
    rows.append(dict(rows[1]))
    issues = validate(HEADER, rows)
    assert [i.code for i in issues] == ["duplicate-row"]


@pytest.mark.parametrize(("value", "severity"), [("yes", "warning"), ("true", "warning"), ("maybe", "error")])
def test_invalid_published(rows, value, severity):
    rows[0]["Published"] = value
    [issue] = validate(HEADER, rows)
    assert (issue.code, issue.severity) == ("invalid-boolean", severity)


@pytest.mark.parametrize(("value", "severity"), [("Active", "warning"), ("published", "error")])
def test_invalid_status(rows, value, severity):
    rows[0]["Status"] = value
    [issue] = validate(HEADER, rows)
    assert (issue.code, issue.severity) == ("invalid-status", severity)


def test_whitespace(rows):
    rows[0]["Title"] = " Tee "
    assert codes(rows) == {"whitespace"}


def test_html_body_is_not_checked(rows):
    rows[0]["Body (HTML)"] = "  <p>Hello <b>world</b></p>\n"
    assert validate(HEADER, rows) == []


def test_row_numbers_match_spreadsheet(rows):
    rows[1]["Variant SKU"] = "TEE-S"
    [issue] = validate(HEADER, rows)
    assert issue.row == 3
