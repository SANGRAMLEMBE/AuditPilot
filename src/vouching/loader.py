"""
Robust table loading for the Sales Vouching tab.

Real-world exports (Tally, bank portals, manual Excel edits) often prepend
title rows or metadata before the real header — a plain pd.read_csv() then
throws a raw ParserError straight into the Streamlit UI. This module recovers
from that where it safely can, and otherwise raises a clear, user-facing
message instead of letting the app crash.

Recovery is fuzzy only about WHERE the header row is — once found, every
value is parsed exactly as written. Nothing here invents or guesses data.
"""
from __future__ import annotations

import io

import pandas as pd


class TableParseError(Exception):
    """Safe to show directly to the user via st.error()."""


REQUIRED_COLUMNS: dict[str, list[str]] = {
    "PO_Data":        ["PO_No", "PO_Date", "Customer_Name", "GSTIN", "Product", "Qty", "Rate", "Taxable_Amt"],
    "SO_Data":        ["SO_No", "PO_Ref", "SO_Date", "Customer_Name", "Qty", "Taxable_Amt"],
    "DC_Data":        ["DC_No", "SO_Ref", "Dispatch_Date", "Qty_Dispatched"],
    "Invoice_Data":   ["Invoice_No", "DC_Ref", "Invoice_Date", "Customer_Name", "GSTIN",
                        "Taxable_Amt", "GST_Amt", "Total_Invoice_Value"],
    "Sales_Register": ["Voucher_No", "Invoice_No", "Entry_Date", "Customer_Name",
                        "Taxable_Amt", "GST_Amt", "Total_Value"],
    "GSTR1_Data":     ["GST_Invoice_No", "GSTIN", "Taxable_Amt", "GST_Amt", "Filing_Period"],
}


def load_sheet(raw: bytes, filename: str, sheet: str) -> pd.DataFrame:
    """
    Parse an uploaded PO/SO/DC/Invoice/Sales Register/GSTR-1 file and
    validate it has the columns that vouching engine expects.
    Raises TableParseError with a message safe to show the user directly.
    """
    df = _read_table(raw, filename)
    df = df.loc[:, ~df.columns.astype(str).str.match(r"^Unnamed")]  # drop stray blank columns
    _validate_columns(df, sheet, filename)
    return df


def _read_table(raw: bytes, filename: str) -> pd.DataFrame:
    if filename.lower().endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(io.BytesIO(raw))
        except Exception as e:
            raise TableParseError(f"{filename}: could not read as Excel — {e}") from e

    if not raw.strip():
        raise TableParseError(f"{filename}: file is empty.")

    # Fast path — a clean, single-table CSV.
    try:
        return pd.read_csv(io.BytesIO(raw))
    except (pd.errors.ParserError, UnicodeDecodeError):
        pass  # fall through to recovery

    # Recovery 1: title/metadata rows before the real header. The real data
    # table is a block of lines that all share the same column count and
    # runs to the end of the file, so scan backward from the last non-blank
    # line to find where that block starts — that's the header row. (Using
    # the single most-common count instead would misfire whenever there are
    # more title rows than data rows.)
    text = raw.decode("utf-8-sig", errors="replace")
    non_blank = [(i, line) for i, line in enumerate(text.splitlines()) if line.strip()]
    if non_blank:
        block_count = non_blank[-1][1].count(",")
        pos = len(non_blank) - 1
        while pos > 0 and non_blank[pos - 1][1].count(",") == block_count:
            pos -= 1
        header_idx = non_blank[pos][0]
        if header_idx > 0:
            try:
                return pd.read_csv(io.BytesIO(raw), skiprows=header_idx)
            except (pd.errors.ParserError, UnicodeDecodeError):
                pass

    # Recovery 2: tolerant python-engine parse, skip rows that still don't fit.
    try:
        return pd.read_csv(io.BytesIO(raw), engine="python", sep=None, on_bad_lines="skip")
    except Exception as e:
        raise TableParseError(
            f"{filename}: could not parse as CSV. Make sure it's a plain "
            f"comma-separated export with one header row and no title rows above it. ({e})"
        ) from e


def _validate_columns(df: pd.DataFrame, sheet: str, filename: str) -> None:
    required = REQUIRED_COLUMNS.get(sheet, [])
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise TableParseError(
            f"{filename}: missing expected column(s) {missing}. "
            f"{sheet} must have columns: {required}"
        )
