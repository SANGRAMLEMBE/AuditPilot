"""
Regression test for a real bug: uploading a CSV with title/metadata rows
above the real header crashed the app with a raw pandas ParserError
("Expected 2 fields in line 8, saw 8"). load_sheet() must recover from
this shape and, when it truly can't, raise TableParseError (never let a
raw traceback reach the user).
"""
import pytest

from src.vouching.loader import load_sheet, TableParseError


def test_recovers_from_title_rows_before_header():
    # Mirrors the reported bug: 6 metadata lines with 2 fields each, then a
    # blank-ish line, then the real 8-column PO_Data table from line 8.
    csv_text = (
        "Company Report,Sharma Traders Pvt Ltd\n"
        "Generated On,01-Apr-2026\n"
        "Period,Apr 2026\n"
        "Prepared By,Audit Team\n"
        "Status,Final\n"
        "Confidential,Internal Use Only\n"
        "\n"
        "PO_No,PO_Date,Customer_Name,GSTIN,Product,Qty,Rate,Taxable_Amt\n"
        "PO001,01-04-2026,Alpha Traders,27AAAAA1111A1Z5,Laptop Bag,100,500,50000\n"
        "PO002,02-04-2026,Beta Stores,27BBBBB2222B1Z5,Mouse,200,300,60000\n"
    )
    df = load_sheet(csv_text.encode("utf-8"), "PO_Data_export.csv", "PO_Data")
    assert list(df.columns) == [
        "PO_No", "PO_Date", "Customer_Name", "GSTIN", "Product", "Qty", "Rate", "Taxable_Amt",
    ]
    assert len(df) == 2
    assert df.iloc[0]["PO_No"] == "PO001"
    assert int(df.iloc[1]["Taxable_Amt"]) == 60000


def test_clean_csv_still_parses_normally():
    csv_text = "PO_No,PO_Date,Customer_Name,GSTIN,Product,Qty,Rate,Taxable_Amt\nPO001,01-04-2026,X,27AAAAA1111A1Z5,Widget,10,100,1000\n"
    df = load_sheet(csv_text.encode("utf-8"), "clean.csv", "PO_Data")
    assert len(df) == 1


def test_missing_required_columns_raises_friendly_error():
    csv_text = "Foo,Bar\n1,2\n"
    with pytest.raises(TableParseError, match="missing expected column"):
        load_sheet(csv_text.encode("utf-8"), "wrong.csv", "PO_Data")


def test_empty_file_raises_friendly_error():
    with pytest.raises(TableParseError, match="empty"):
        load_sheet(b"", "empty.csv", "PO_Data")


def test_unparseable_garbage_raises_friendly_error_not_crash():
    # No comma structure at all — should not throw a raw pandas exception.
    garbage = b"\x00\x01\x02 not a csv at all \xff\xfe"
    with pytest.raises(TableParseError):
        load_sheet(garbage, "garbage.csv", "PO_Data")
