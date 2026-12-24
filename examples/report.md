# Shopify CSV report: `messy_products.csv`

- Rows: **13**
- Products: **5**
- Errors: **10**
- Warnings: **11**

## Issues

| Row | Severity | Rule | Column | Message |
|---:|---|---|---|---|
| 3 | warning | `whitespace` | Variant Inventory Qty | Leading/trailing whitespace |
| 5 | warning | `duplicate-row` | - | Exact duplicate of row 4 |
| 6 | warning | `invalid-handle` | Handle | Handle 'Canvas Tote Bag' is not URL-safe (expected 'canvas-tote-bag') |
| 6 | error | `invalid-image-url` | Image Src | 'tote-natural.jpg' is not an http(s) URL |
| 6 | warning | `invalid-boolean` | Published | 'yes' should be TRUE or FALSE |
| 6 | warning | `invalid-status` | Status | 'Active' should be one of active, draft, archived |
| 6 | warning | `whitespace` | Title | Leading/trailing whitespace |
| 6 | error | `invalid-price` | Variant Price | '$22.00' is not a valid non-negative number |
| 6 | warning | `invalid-boolean` | Variant Requires Shipping | 'yes' should be TRUE or FALSE |
| 6 | warning | `invalid-boolean` | Variant Taxable | 'no' should be TRUE or FALSE |
| 7 | error | `missing-title` | Title | First row of 'merino-beanie' has no Title |
| 7 | warning | `compare-at-below-price` | Variant Compare At Price | Compare-at price 20.00 is lower than price 28.00 |
| 8 | warning | `title-not-first-row` | Title | Title belongs only on the first row of a product |
| 8 | error | `invalid-inventory` | Variant Inventory Qty | 'lots' is not a whole number |
| 11 | error | `duplicate-sku` | Variant SKU | SKU 'TEE-BLK-S' also used at row 2 |
| 12 | error | `option-value-missing` | Option1 Value | Product defines option 'Size' but this variant has no value |
| 13 | error | `invalid-boolean` | Published | 'maybe' should be TRUE or FALSE |
| 13 | error | `invalid-status` | Status | 'published' should be one of active, draft, archived |
| 14 | error | `duplicate-handle` | Handle | Handle 'classic-crew-tee' was already used at row 2; rows for one product must be contiguous |
| 14 | error | `option-value-missing` | Option2 Value | Product defines option 'Color' but this variant has no value |
| 14 | warning | `title-not-first-row` | Title | Title belongs only on the first row of a product |

## Fixes applied

- moved Title to first row: 1
- normalized booleans: 3
- normalized status: 1
- removed duplicate rows: 1
- slugified handles: 1
- trimmed whitespace: 2

## Remaining after fix

- Row 5: `invalid-image-url` 'tote-natural.jpg' is not an http(s) URL
- Row 5: `invalid-price` '$22.00' is not a valid non-negative number
- Row 6: `compare-at-below-price` Compare-at price 20.00 is lower than price 28.00
- Row 7: `invalid-inventory` 'lots' is not a whole number
- Row 10: `duplicate-sku` SKU 'TEE-BLK-S' also used at row 2
- Row 11: `option-value-missing` Product defines option 'Size' but this variant has no value
- Row 12: `invalid-boolean` 'maybe' should be TRUE or FALSE
- Row 12: `invalid-status` 'published' should be one of active, draft, archived
- Row 13: `duplicate-handle` Handle 'classic-crew-tee' was already used at row 2; rows for one product must be contiguous
- Row 13: `option-value-missing` Product defines option 'Color' but this variant has no value
- Row 13: `title-not-first-row` Title belongs only on the first row of a product
