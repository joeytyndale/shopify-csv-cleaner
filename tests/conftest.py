import pytest

HEADER = [
    "Handle", "Title", "Body (HTML)", "Published", "Option1 Name", "Option1 Value",
    "Option2 Name", "Option2 Value", "Variant SKU", "Variant Inventory Qty", "Variant Price",
    "Variant Compare At Price", "Variant Requires Shipping", "Image Src", "Status",
]  # fmt: skip


def make_row(**values):
    row = dict.fromkeys(HEADER, "")
    row.update({key.replace("_", " "): value for key, value in values.items()})
    return row


def base_rows():
    """A small, valid two-variant product."""
    return [
        make_row(Handle="tee", Title="Tee", Published="TRUE", Option1_Name="Size", Option1_Value="S",
                 Variant_SKU="TEE-S", Variant_Price="10.00", Status="active",
                 Image_Src="https://cdn.shopify.com/tee.jpg"),
        make_row(Handle="tee", Option1_Value="M", Variant_SKU="TEE-M", Variant_Price="10.00"),
    ]  # fmt: skip


@pytest.fixture
def rows():
    return base_rows()
