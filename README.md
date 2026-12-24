# shopify-csv-cleaner

[![CI](https://github.com/joeytyndale/shopify-csv-cleaner/actions/workflows/ci.yml/badge.svg)](https://github.com/joeytyndale/shopify-csv-cleaner/actions/workflows/ci.yml)

Shopify's product importer is unforgiving: one stray space in a handle, a `$` in a price or a variant row
split away from its product, and you get a failed import or worse, a half-imported catalog with duplicate
products. `shopify-csv-cleaner` is a small, dependency-free Python CLI that checks a Shopify product CSV
*before* you upload it, fixes the things that are safe to fix automatically, and gives you a clear,
row-numbered report of everything that still needs a human decision.

## Before / after

[`examples/messy_products.csv`](examples/messy_products.csv) is a realistic messy export: whitespace,
`yes`/`no` booleans, a handle with spaces, a duplicated row, a reused SKU, a split handle and more.

```console
$ cd examples
$ shopify-csv-cleaner messy_products.csv --fix -o cleaned_products.csv --markdown report.md
File: messy_products.csv
Rows: 13   Products: 5   Errors: 10   Warnings: 11

 ROW  SEVERITY  RULE                    COLUMN                      MESSAGE
   3  warning   whitespace              Variant Inventory Qty       Leading/trailing whitespace
   5  warning   duplicate-row           -                           Exact duplicate of row 4
   6  warning   invalid-handle          Handle                      Handle 'Canvas Tote Bag' is not URL-safe (expected 'canvas-tote-bag')
   6  error     invalid-image-url       Image Src                   'tote-natural.jpg' is not an http(s) URL
   6  warning   invalid-boolean         Published                   'yes' should be TRUE or FALSE
   6  warning   invalid-status          Status                      'Active' should be one of active, draft, archived
   6  warning   whitespace              Title                       Leading/trailing whitespace
   6  error     invalid-price           Variant Price               '$22.00' is not a valid non-negative number
   6  warning   invalid-boolean         Variant Requires Shipping   'yes' should be TRUE or FALSE
   6  warning   invalid-boolean         Variant Taxable             'no' should be TRUE or FALSE
   7  error     missing-title           Title                       First row of 'merino-beanie' has no Title
   7  warning   compare-at-below-price  Variant Compare At Price    Compare-at price 20.00 is lower than price 28.00
   8  warning   title-not-first-row     Title                       Title belongs only on the first row of a product
   8  error     invalid-inventory       Variant Inventory Qty       'lots' is not a whole number
  11  error     duplicate-sku           Variant SKU                 SKU 'TEE-BLK-S' also used at row 2
  12  error     option-value-missing    Option1 Value               Product defines option 'Size' but this variant has no value
  13  error     invalid-boolean         Published                   'maybe' should be TRUE or FALSE
  13  error     invalid-status          Status                      'published' should be one of active, draft, archived
  14  error     duplicate-handle        Handle                      Handle 'classic-crew-tee' was already used at row 2; rows for one product must be contiguous
  14  error     option-value-missing    Option2 Value               Product defines option 'Color' but this variant has no value
  14  warning   title-not-first-row     Title                       Title belongs only on the first row of a product

By rule:
  invalid-boolean        4
  invalid-status         2
  option-value-missing   2
  title-not-first-row    2
  whitespace             2
  compare-at-below-price 1
  duplicate-handle       1
  duplicate-row          1
  duplicate-sku          1
  invalid-handle         1
  invalid-image-url      1
  invalid-inventory      1
  invalid-price          1
  missing-title          1

Fixes applied (written to cleaned_products.csv):
  moved Title to first row       1
  normalized booleans            3
  normalized status              1
  removed duplicate rows         1
  slugified handles              1
  trimmed whitespace             2

Remaining after fix: 9 error(s), 2 warning(s) need a human:
  row 5: [invalid-image-url] 'tote-natural.jpg' is not an http(s) URL
  row 5: [invalid-price] '$22.00' is not a valid non-negative number
  row 6: [compare-at-below-price] Compare-at price 20.00 is lower than price 28.00
  row 7: [invalid-inventory] 'lots' is not a whole number
  row 10: [duplicate-sku] SKU 'TEE-BLK-S' also used at row 2
  row 11: [option-value-missing] Product defines option 'Size' but this variant has no value
  row 12: [invalid-boolean] 'maybe' should be TRUE or FALSE
  row 12: [invalid-status] 'published' should be one of active, draft, archived
  row 13: [duplicate-handle] Handle 'classic-crew-tee' was already used at row 2; rows for one product must be contiguous
  row 13: [option-value-missing] Product defines option 'Color' but this variant has no value
  row 13: [title-not-first-row] Title belongs only on the first row of a product
```

The cleaned file is [`examples/cleaned_products.csv`](examples/cleaned_products.csv) and the Markdown report
is [`examples/report.md`](examples/report.md). Row numbers match what you see in Excel or Google Sheets
(header = row 1). The "remaining" section uses row numbers from the cleaned file.

## Install

Requires Python 3.11+. No runtime dependencies.

```bash
pip install git+https://github.com/joeytyndale/shopify-csv-cleaner.git
```

Or from a clone: `pip install -e ".[dev]"` (adds pytest and ruff).

## Usage

```bash
shopify-csv-cleaner products.csv                       # report only
shopify-csv-cleaner products.csv --fix                 # also write products.cleaned.csv
shopify-csv-cleaner products.csv --fix -o clean.csv    # choose the output path
shopify-csv-cleaner products.csv --json report.json --markdown report.md
python -m shopify_csv_cleaner products.csv             # same thing, without the script
```

The exit code is `1` when errors remain (after fixing, if `--fix` is given) and `0` otherwise, so it
drops straight into a CI job or a pre-import script.

## Checks

| Rule | Severity | What it catches | Auto-fix |
|---|---|---|---|
| `missing-column` | error | `Handle` or `Title` column missing | - |
| `missing-handle` | error | Row with an empty Handle | - |
| `invalid-handle` | warning | Handle isn't a URL slug (`Canvas Tote Bag`) | slugify |
| `duplicate-handle` | error | Same handle in two separate blocks (usually two products colliding) | - |
| `missing-title` | error | First row of a product has no Title | moved from a later row if present |
| `title-not-first-row` | warning | Title repeated on variant rows | cleared |
| `option-value-missing` | error | Product defines an option but a variant has no value for it | - |
| `option-name-missing` | error | Option value with no option name on the product's first row | - |
| `option-name-mismatch` | warning | Variant row names an option differently from the first row | - |
| `duplicate-variant` | error | Two variants of one product with the same option values | - |
| `invalid-price` | error | Price, Compare-at price or Cost per item isn't a non-negative number | - |
| `compare-at-below-price` | warning | Compare-at price lower than price (no sale badge, confusing) | - |
| `invalid-inventory` | error | Inventory quantity isn't a whole number | - |
| `invalid-image-url` | error | `Image Src` / `Variant Image` isn't an absolute http(s) URL | - |
| `duplicate-sku` | error | Same SKU on more than one row | - |
| `duplicate-row` | warning | Exact duplicate row | removed |
| `invalid-boolean` | warning / error | `Published`, `Variant Requires Shipping`, `Variant Taxable`, `Gift Card` not `TRUE`/`FALSE` | `yes`/`no`/`1`/`0`/`true` normalized |
| `invalid-status` | warning / error | `Status` not `active`/`draft`/`archived` | case normalized |
| `whitespace` | warning | Leading/trailing spaces in any cell | trimmed |

Image-only rows (Handle plus image columns) are recognized and not treated as variants. `Body (HTML)` is
never checked or modified. Fixes are deliberately conservative: anything that needs judgment (a `$22.00`
price, a reused SKU, two products sharing a handle) is reported, not guessed at.

## Development

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest
```

## Need this done for your store?

Messy catalog, migration or inventory sync that needs more than a script? [rivetko.com](https://rivetko.com)

## License

MIT, see [LICENSE](LICENSE).
