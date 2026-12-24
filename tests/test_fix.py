from conftest import HEADER, make_row

from shopify_csv_cleaner.core import fix, slugify, validate


def test_slugify():
    assert slugify("  Café Crème Tee! ") == "cafe-creme-tee"


def test_trims_whitespace_but_not_html(rows):
    rows[0]["Title"] = "  Tee "
    rows[0]["Body (HTML)"] = "  <p>Keep   me</p>\n"
    cleaned, fixes = fix(rows)
    assert cleaned[0]["Title"] == "Tee"
    assert cleaned[0]["Body (HTML)"] == "  <p>Keep   me</p>\n"
    assert fixes["trimmed whitespace"] == 1


def test_normalizes_booleans_and_status(rows):
    rows[0].update({"Published": "yes", "Variant Requires Shipping": "0", "Status": "Draft"})
    cleaned, _ = fix(rows)
    assert (cleaned[0]["Published"], cleaned[0]["Variant Requires Shipping"]) == ("TRUE", "FALSE")
    assert cleaned[0]["Status"] == "draft"


def test_leaves_unknown_values_alone(rows):
    rows[0].update({"Published": "maybe", "Status": "published"})
    cleaned, _ = fix(rows)
    assert (cleaned[0]["Published"], cleaned[0]["Status"]) == ("maybe", "published")


def test_slugifies_handles(rows):
    for row in rows:
        row["Handle"] = "Classic Tee"
    cleaned, fixes = fix(rows)
    assert {row["Handle"] for row in cleaned} == {"classic-tee"}
    assert fixes["slugified handles"] == 2


def test_removes_exact_duplicate_rows(rows):
    rows.append(dict(rows[1]))
    cleaned, fixes = fix(rows)
    assert len(cleaned) == 2
    assert fixes["removed duplicate rows"] == 1


def test_moves_title_to_first_row(rows):
    rows[0]["Title"], rows[1]["Title"] = "", "Tee"
    cleaned, _ = fix(rows)
    assert [row["Title"] for row in cleaned] == ["Tee", ""]


def test_does_not_touch_titles_of_split_handles(rows):
    rows.append(make_row(Handle="mug", Title="Mug", Variant_SKU="MUG"))
    rows.append(make_row(Handle="tee", Title="Navy Tee", Variant_SKU="TEE-N"))
    cleaned, _ = fix(rows)
    assert cleaned[-1]["Title"] == "Navy Tee"


def test_fixed_file_validates_clean(rows):
    rows[0].update({"Handle": " Tee", "Published": "Yes", "Status": "ACTIVE"})
    rows[1].update({"Handle": "Tee", "Title": "Tee"})
    rows.append(dict(rows[1]))
    cleaned, _ = fix(rows)
    assert validate(HEADER, cleaned) == []
