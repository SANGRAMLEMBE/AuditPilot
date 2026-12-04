"""
Cross-document verification engine.

Every finding here is produced by deterministic tax logic — never by a model.
All money math uses Decimal (never float). All rates/tolerances come from
config/tax_rules.yaml via src.config.
"""
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from src.config import gst_slabs, invoice_math_tolerance, money_tolerance

ZERO = Decimal("0")
RATE_TOLERANCE = Decimal("0.3")  # percentage points, absorbs per-line rounding


@dataclass
class Discrepancy:
    severity: str          # HIGH | MEDIUM | LOW
    category: str
    description: str
    expected: str
    found: str
    documents_involved: list[str] = field(default_factory=list)
    rule_ref: str = ""     # which rule proved it, e.g. "config/tax_rules.yaml: gst_slabs"


def run_verification(documents: list[dict]) -> list[Discrepancy]:
    by_type: dict[str, list[dict]] = {}
    for doc in documents:
        by_type.setdefault(doc["type"], []).append(doc)

    results: list[Discrepancy] = []
    results.extend(_invoice_math(by_type.get("SALES_INVOICE", []) + by_type.get("PURCHASE_INVOICE", [])))
    results.extend(_gst_rate_check(by_type.get("SALES_INVOICE", []) + by_type.get("PURCHASE_INVOICE", [])))
    results.extend(_gst_reconcile(
        by_type.get("SALES_INVOICE", []),
        by_type.get("PURCHASE_INVOICE", []),
        by_type.get("GSTR_1", []),
        by_type.get("GSTR_3B", []),
    ))
    results.extend(_tds_check(by_type.get("TDS_CERTIFICATE", [])))
    results.extend(_bank_balance(by_type.get("BANK_STATEMENT", [])))
    return results


# ── helpers ────────────────────────────────────────────────────────────────

def _d(fields: dict, key: str) -> Decimal:
    """Field value as Decimal. Anything unparseable is 0 — never guessed."""
    v = fields.get(key)
    if v in (None, "", "null"):
        return ZERO
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError):
        return ZERO


def _sum_tax(invoices: list[dict]) -> Decimal:
    total = ZERO
    for inv in invoices:
        f = inv.get("fields", {})
        total += _d(f, "cgst_amount") + _d(f, "sgst_amount") + _d(f, "igst_amount")
    return total


def _sum_taxable(invoices: list[dict]) -> Decimal:
    return sum((_d(inv.get("fields", {}), "taxable_amount") for inv in invoices), ZERO)


# ── checks ─────────────────────────────────────────────────────────────────

def _invoice_math(invoices: list[dict]) -> list[Discrepancy]:
    tol = invoice_math_tolerance()
    out = []
    for inv in invoices:
        f = inv.get("fields", {})
        taxable = _d(f, "taxable_amount")
        cgst    = _d(f, "cgst_amount")
        sgst    = _d(f, "sgst_amount")
        igst    = _d(f, "igst_amount")
        total   = _d(f, "total_amount")
        if taxable > ZERO and total > ZERO:
            expected = taxable + cgst + sgst + igst
            if abs(expected - total) > tol:
                out.append(Discrepancy(
                    severity="MEDIUM",
                    category="INVOICE_MATH_ERROR",
                    description=f"Invoice total arithmetic mismatch in {inv['filename']}",
                    expected=f"₹{expected:,.2f}",
                    found=f"₹{total:,.2f}",
                    documents_involved=[inv["filename"]],
                    rule_ref="config/tax_rules.yaml: invoice_math_tolerance_inr",
                ))
    return out


def _gst_rate_check(invoices: list[dict]) -> list[Discrepancy]:
    """
    Applied GST rate must be a configured slab, and the tax type must be
    consistent: CGST+SGST split equally (intra-state) OR IGST alone
    (inter-state) — never both.
    """
    slabs = gst_slabs()
    tol   = money_tolerance()
    out = []
    for inv in invoices:
        f = inv.get("fields", {})
        taxable = _d(f, "taxable_amount")
        cgst    = _d(f, "cgst_amount")
        sgst    = _d(f, "sgst_amount")
        igst    = _d(f, "igst_amount")
        tax     = cgst + sgst + igst
        if taxable <= ZERO or tax <= ZERO:
            continue

        # tax type: IGST and CGST/SGST are mutually exclusive
        if igst > ZERO and (cgst > ZERO or sgst > ZERO):
            out.append(Discrepancy(
                severity="HIGH",
                category="TAX_TYPE_MIXED",
                description=f"Both IGST and CGST/SGST charged in {inv['filename']} — "
                            "a supply is either intra-state or inter-state, never both",
                expected="IGST alone (inter-state) OR CGST+SGST (intra-state)",
                found=f"CGST ₹{cgst:,.2f} · SGST ₹{sgst:,.2f} · IGST ₹{igst:,.2f}",
                documents_involved=[inv["filename"]],
                rule_ref="GST law: Sec 7/8 IGST Act — supply type determines tax type",
            ))

        # intra-state split must be equal
        if igst == ZERO and cgst > ZERO and sgst > ZERO and abs(cgst - sgst) > tol:
            out.append(Discrepancy(
                severity="MEDIUM",
                category="CGST_SGST_SPLIT_UNEQUAL",
                description=f"CGST and SGST are not equal in {inv['filename']}",
                expected="CGST = SGST (equal halves of the GST rate)",
                found=f"CGST ₹{cgst:,.2f} vs SGST ₹{sgst:,.2f}",
                documents_involved=[inv["filename"]],
                rule_ref="GST law: intra-state tax splits equally",
            ))

        # applied rate must be a configured slab
        rate = (tax / taxable) * Decimal("100")
        if not any(abs(rate - slab) <= RATE_TOLERANCE for slab in slabs):
            nearest = min(slabs, key=lambda s: abs(rate - s))
            expected_tax = (taxable * nearest / Decimal("100"))
            out.append(Discrepancy(
                severity="HIGH",
                category="GST_RATE_INVALID",
                description=f"GST charged at {rate:.2f}% in {inv['filename']} — "
                            "not a configured GST slab",
                expected=f"Nearest slab {nearest}% → ₹{expected_tax:,.2f}",
                found=f"₹{tax:,.2f} ({rate:.2f}%)",
                documents_involved=[inv["filename"]],
                rule_ref="config/tax_rules.yaml: gst_slabs",
            ))
    return out


def _gst_reconcile(
    sales: list[dict],
    purchases: list[dict],
    gstr1s: list[dict],
    gstr3bs: list[dict],
) -> list[Discrepancy]:
    tol = money_tolerance()
    out = []

    # Sales invoices vs GSTR-1
    if sales and gstr1s:
        inv_taxable = _sum_taxable(sales)
        inv_tax     = _sum_tax(sales)
        for g1 in gstr1s:
            f = g1.get("fields", {})
            g1_taxable = _d(f, "total_taxable_value")
            g1_tax     = _d(f, "total_tax")
            if g1_taxable > ZERO and abs(inv_taxable - g1_taxable) > tol:
                out.append(Discrepancy(
                    severity="HIGH",
                    category="GST_SALES_MISMATCH",
                    description="Sales invoice taxable total doesn't match GSTR-1 reported value",
                    expected=f"GSTR-1 taxable: ₹{g1_taxable:,.2f}",
                    found=f"Invoice taxable: ₹{inv_taxable:,.2f}",
                    documents_involved=[g1["filename"]] + [i["filename"] for i in sales],
                    rule_ref="GSTR-1 outward supplies must equal books",
                ))
            if g1_tax > ZERO and abs(inv_tax - g1_tax) > tol:
                out.append(Discrepancy(
                    severity="HIGH",
                    category="GST_TAX_MISMATCH",
                    description="Sales invoice tax total doesn't match GSTR-1 reported tax",
                    expected=f"GSTR-1 tax: ₹{g1_tax:,.2f}",
                    found=f"Invoice tax: ₹{inv_tax:,.2f}",
                    documents_involved=[g1["filename"]] + [i["filename"] for i in sales],
                    rule_ref="GSTR-1 tax must equal invoice tax totals",
                ))

    # Purchase invoices ITC vs GSTR-3B ITC
    if purchases and gstr3bs:
        eligible = [p for p in purchases if p.get("fields", {}).get("itc_eligible") is not False]
        itc_from_invoices = _sum_tax(eligible)
        for g3b in gstr3bs:
            f = g3b.get("fields", {})
            claimed = _d(f, "itc_claimed_igst") + _d(f, "itc_claimed_cgst") + _d(f, "itc_claimed_sgst")
            if claimed > ZERO and abs(itc_from_invoices - claimed) > tol:
                out.append(Discrepancy(
                    severity="HIGH",
                    category="ITC_CLAIM_MISMATCH",
                    description="ITC claimed in GSTR-3B doesn't match purchase invoice tax amounts",
                    expected=f"Invoice ITC: ₹{itc_from_invoices:,.2f}",
                    found=f"GSTR-3B claimed: ₹{claimed:,.2f}",
                    documents_involved=[g3b["filename"]] + [p["filename"] for p in eligible],
                    rule_ref="ITC claim must be backed by eligible purchase invoices",
                ))

    return out


def _tds_check(certs: list[dict]) -> list[Discrepancy]:
    tol = money_tolerance()
    out = []
    for cert in certs:
        f = cert.get("fields", {})
        deducted  = _d(f, "tds_deducted")
        deposited = _d(f, "tds_deposited")
        if deducted > ZERO and deposited > ZERO and abs(deducted - deposited) > tol:
            out.append(Discrepancy(
                severity="HIGH",
                category="TDS_DEPOSIT_MISMATCH",
                description=f"TDS deducted does not match deposited in {cert['filename']}",
                expected=f"Deducted: ₹{deducted:,.2f}",
                found=f"Deposited: ₹{deposited:,.2f}",
                documents_involved=[cert["filename"]],
                rule_ref="TDS deducted must be deposited in full",
            ))
    return out


def _bank_balance(stmts: list[dict]) -> list[Discrepancy]:
    tol = money_tolerance()
    out = []
    for stmt in stmts:
        f = stmt.get("fields", {})
        opening = _d(f, "opening_balance")
        closing = _d(f, "closing_balance")
        credits = _d(f, "total_credits")
        debits  = _d(f, "total_debits")
        if opening > ZERO and credits > ZERO and debits > ZERO:
            expected = opening + credits - debits
            if abs(expected - closing) > tol:
                out.append(Discrepancy(
                    severity="MEDIUM",
                    category="BANK_BALANCE_MISMATCH",
                    description=f"Bank statement closing balance doesn't reconcile in {stmt['filename']}",
                    expected=f"Calculated: ₹{expected:,.2f}",
                    found=f"Stated: ₹{closing:,.2f}",
                    documents_involved=[stmt["filename"]],
                    rule_ref="opening + credits − debits = closing",
                ))
    return out
