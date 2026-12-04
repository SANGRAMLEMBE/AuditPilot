"""
Sales Vouching Engine
Chains: PO -> SO -> DC -> Invoice -> Sales Register -> GSTR-1
Runs 8 audit checks per transaction and returns structured results.
"""
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

import pandas as pd

from src.config import money_tolerance, qty_tolerance


# ── Result types ───────────────────────────────────────────────────────────

@dataclass
class VouchIssue:
    check: str       # e.g. "GST_SR_MISMATCH"
    severity: str    # HIGH | MEDIUM | LOW
    description: str
    expected: str
    found: str


@dataclass
class VouchResult:
    seq: int
    po_no: str
    so_no: str
    dc_no: str
    invoice_no: str
    customer: str
    taxable_amt: float
    status: str       # PASS | FAIL
    issues: list[VouchIssue] = field(default_factory=list)


# ── Main entry point ───────────────────────────────────────────────────────

def run_vouching(
    po_df: pd.DataFrame,
    so_df: pd.DataFrame,
    dc_df: pd.DataFrame,
    inv_df: pd.DataFrame,
    sr_df: pd.DataFrame,
    gstr_df: pd.DataFrame,
) -> list[VouchResult]:
    """
    Run full 6-document chain matching and return one VouchResult per PO row.
    """
    # Pre-compute duplicate invoice numbers across the entire Invoice_Data
    dup_inv_nos: set[str] = set(
        inv_df[inv_df.duplicated("Invoice_No", keep=False)]["Invoice_No"].tolist()
    )

    results: list[VouchResult] = []
    for _, po in po_df.iterrows():
        results.append(_check_chain(po, so_df, dc_df, inv_df, sr_df, gstr_df, dup_inv_nos))

    return results


# ── Chain walker ───────────────────────────────────────────────────────────

def _check_chain(po, so_df, dc_df, inv_df, sr_df, gstr_df, dup_inv_nos) -> VouchResult:
    po_no    = str(po["PO_No"])
    customer = str(po["Customer_Name"])
    po_tax   = _f(po["Taxable_Amt"])
    issues: list[VouchIssue] = []

    # ── 1. Find SO ────────────────────────────────────────────────────────
    so_match = so_df[so_df["PO_Ref"].astype(str) == po_no]
    if so_match.empty:
        issues.append(VouchIssue("MISSING_SO", "HIGH",
            f"No Sales Order found for {po_no}",
            f"SO with PO_Ref={po_no}", "Not found"))
        return _result(po_no, "N/A", "N/A", "N/A", customer, po_tax, issues)

    so = so_match.iloc[0]
    so_no  = str(so["SO_No"])
    so_tax = _f(so["Taxable_Amt"])
    so_qty = _f(so["Qty"])

    # CHECK: PO vs SO amount
    if abs(so_tax - po_tax) > money_tolerance():
        issues.append(VouchIssue("PO_SO_AMT_MISMATCH", "HIGH",
            "Sales Order value exceeds Purchase Order sanctioned amount",
            f"PO: Rs.{po_tax:,.0f}", f"SO: Rs.{so_tax:,.0f}"))

    # ── 2. Find DC ────────────────────────────────────────────────────────
    dc_match = dc_df[dc_df["SO_Ref"].astype(str) == so_no]
    if dc_match.empty:
        issues.append(VouchIssue("MISSING_DC", "HIGH",
            f"No Delivery Challan for SO {so_no}",
            f"DC with SO_Ref={so_no}", "Not found"))
        return _result(po_no, so_no, "N/A", "N/A", customer, po_tax, issues)

    dc = dc_match.iloc[0]
    dc_no  = str(dc["DC_No"])
    dc_qty = _f(dc["Qty_Dispatched"])

    # CHECK: DC qty vs SO qty
    if dc_qty > so_qty + qty_tolerance():
        issues.append(VouchIssue("DC_QTY_EXCESS", "HIGH",
            "Quantity dispatched exceeds quantity ordered in Sales Order",
            f"SO Qty: {int(so_qty)}", f"DC Qty: {int(dc_qty)}"))

    # ── 3. Find Invoice ───────────────────────────────────────────────────
    inv_match = inv_df[inv_df["DC_Ref"].astype(str) == dc_no]
    if inv_match.empty:
        issues.append(VouchIssue("MISSING_INVOICE", "HIGH",
            f"No Invoice found for DC {dc_no}",
            f"Invoice with DC_Ref={dc_no}", "Not found"))
        return _result(po_no, so_no, dc_no, "N/A", customer, po_tax, issues)

    inv      = inv_match.iloc[0]
    inv_no   = str(inv["Invoice_No"])
    inv_tax  = _f(inv["Taxable_Amt"])
    inv_gst  = _f(inv["GST_Amt"])
    inv_gstin = str(inv["GSTIN"]).strip()
    inv_date = str(inv["Invoice_Date"]).strip()

    # CHECK: Duplicate invoice number
    if inv_no in dup_inv_nos:
        issues.append(VouchIssue("DUPLICATE_INVOICE_NO", "HIGH",
            f"Invoice number {inv_no} is used more than once — possible fraud risk",
            "Unique invoice number per transaction",
            f"Duplicate: {inv_no}"))

    # ── 4. Find Sales Register entry ──────────────────────────────────────
    sr_match = sr_df[sr_df["Invoice_No"].astype(str) == inv_no]
    if sr_match.empty:
        issues.append(VouchIssue("MISSING_SR_ENTRY", "HIGH",
            f"No Sales Register entry for Invoice {inv_no}",
            "Accounting entry in Sales Register",
            "Not found"))
    else:
        sr = sr_match.iloc[0]
        sr_tax = _f(sr["Taxable_Amt"])
        sr_gst = _f(sr["GST_Amt"])

        # CHECK: Invoice taxable vs SR taxable
        if abs(sr_tax - inv_tax) > money_tolerance():
            issues.append(VouchIssue("SR_TAXABLE_MISMATCH", "HIGH",
                "Sales Register taxable amount differs from Invoice",
                f"Invoice: Rs.{inv_tax:,.0f}",
                f"SR: Rs.{sr_tax:,.0f}"))

        # CHECK: Invoice GST vs SR GST
        if abs(sr_gst - inv_gst) > money_tolerance():
            issues.append(VouchIssue("GST_SR_MISMATCH", "HIGH",
                "GST amount in Sales Register differs from Invoice",
                f"Invoice GST: Rs.{inv_gst:,.0f}",
                f"SR GST: Rs.{sr_gst:,.0f}"))

    # ── 5. Find GSTR-1 entry ──────────────────────────────────────────────
    gstr_match = gstr_df[gstr_df["GST_Invoice_No"].astype(str) == inv_no]
    if gstr_match.empty:
        issues.append(VouchIssue("INVOICE_MISSING_GSTR1", "HIGH",
            f"Invoice {inv_no} not reported in GSTR-1 — compliance risk",
            "Invoice present in GSTR-1",
            "Not found in GSTR-1"))
    else:
        gstr = gstr_match.iloc[0]
        gstr_gstin  = str(gstr["GSTIN"]).strip()
        gstr_gst    = _f(gstr["GST_Amt"])
        gstr_period = str(gstr["Filing_Period"]).strip()

        # CHECK: GSTIN match Invoice vs GSTR-1
        if gstr_gstin != inv_gstin:
            issues.append(VouchIssue("GSTIN_MISMATCH", "HIGH",
                "Customer GSTIN in GSTR-1 does not match Invoice GSTIN",
                f"Invoice: {inv_gstin}",
                f"GSTR-1: {gstr_gstin}"))

        # CHECK: GST amount Invoice vs GSTR-1
        if abs(gstr_gst - inv_gst) > money_tolerance():
            issues.append(VouchIssue("GST_GSTR1_MISMATCH", "MEDIUM",
                "GST amount in GSTR-1 differs from Invoice",
                f"Invoice: Rs.{inv_gst:,.0f}",
                f"GSTR-1: Rs.{gstr_gst:,.0f}"))

        # CHECK: Invoice date vs GSTR-1 filing period
        if _period_mismatch(inv_date, gstr_period):
            issues.append(VouchIssue("TIMING_MISMATCH", "MEDIUM",
                f"Invoice dated {inv_date} but filed in GSTR-1 period {gstr_period}",
                f"Period matching invoice month",
                f"Filed as: {gstr_period}"))

    status = "FAIL" if issues else "PASS"
    return _result(po_no, so_no, dc_no, inv_no, customer, po_tax, issues, status)


# ── Helpers ────────────────────────────────────────────────────────────────

def _result(po_no, so_no, dc_no, inv_no, customer, taxable, issues, status=None) -> VouchResult:
    s = status if status else ("FAIL" if issues else "PASS")
    return VouchResult(
        seq=_seq(po_no), po_no=po_no, so_no=so_no, dc_no=dc_no,
        invoice_no=inv_no, customer=customer, taxable_amt=float(taxable),
        status=s, issues=issues,
    )


def _f(v) -> Decimal:
    """Money/qty as Decimal — never float (Operating Manual rule)."""
    try:
        return Decimal(str(v))
    except (TypeError, ValueError, InvalidOperation):
        return Decimal("0")


def _seq(po_no: str) -> int:
    try:
        return int(str(po_no).replace("PO", ""))
    except ValueError:
        return 0


def _period_mismatch(inv_date: str, filing_period: str) -> bool:
    """Return True if invoice month doesn't match GSTR-1 filing period."""
    month_map = {
        "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
        "05": "May", "06": "Jun", "07": "Jul", "08": "Aug",
        "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
    }
    try:
        parts  = inv_date.split("-")                  # DD-MM-YYYY
        month  = month_map.get(parts[1], "")
        year   = parts[2]
        expected = f"{month}-{year}"
        return expected != filing_period
    except Exception:
        return False
