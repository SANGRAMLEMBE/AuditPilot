"""
Verification engine tests — one clean case and one seeded case per check.
No LLM involved: the engine is pure deterministic logic.
"""
from src.verification.engine import run_verification


def _doc(filename, dtype, **fields):
    return {"filename": filename, "type": dtype, "confidence": 0.95,
            "status": "Processed", "fields": fields}


def _clean_docs():
    """A fully consistent document set — must produce ZERO findings."""
    return [
        _doc("inv1.pdf", "SALES_INVOICE",
             invoice_number="INV-001", taxable_amount=100000,
             cgst_amount=9000, sgst_amount=9000, igst_amount=0,
             total_amount=118000),
        _doc("inv2.pdf", "SALES_INVOICE",
             invoice_number="INV-002", taxable_amount=50000,
             cgst_amount=0, sgst_amount=0, igst_amount=9000,
             total_amount=59000),
        _doc("gstr1.pdf", "GSTR_1",
             total_taxable_value=150000, total_tax=27000),
        _doc("pinv1.pdf", "PURCHASE_INVOICE",
             taxable_amount=80000, cgst_amount=7200, sgst_amount=7200,
             igst_amount=0, total_amount=94400, itc_eligible=True),
        _doc("gstr3b.pdf", "GSTR_3B",
             itc_claimed_cgst=7200, itc_claimed_sgst=7200, itc_claimed_igst=0),
        _doc("tds.pdf", "TDS_CERTIFICATE",
             tds_deducted=15000, tds_deposited=15000),
        _doc("bank.pdf", "BANK_STATEMENT",
             opening_balance=200000, total_credits=500000,
             total_debits=300000, closing_balance=400000),
    ]


def test_clean_set_produces_zero_findings():
    assert run_verification(_clean_docs()) == []


def _cats(discs):
    return {d.category for d in discs}


def test_invoice_math_error_caught():
    docs = [_doc("bad.pdf", "SALES_INVOICE",
                 taxable_amount=100000, cgst_amount=9000, sgst_amount=9000,
                 igst_amount=0, total_amount=120000)]  # should be 118000
    assert "INVOICE_MATH_ERROR" in _cats(run_verification(docs))


def test_gst_rate_invalid_caught():
    # 12000/100000 = 12% is a slab → clean; 8% is not a slab → flagged
    ok = [_doc("ok.pdf", "SALES_INVOICE",
               taxable_amount=100000, cgst_amount=6000, sgst_amount=6000,
               igst_amount=0, total_amount=112000)]
    bad = [_doc("bad.pdf", "SALES_INVOICE",
                taxable_amount=100000, cgst_amount=4000, sgst_amount=4000,
                igst_amount=0, total_amount=108000)]
    assert "GST_RATE_INVALID" not in _cats(run_verification(ok))
    assert "GST_RATE_INVALID" in _cats(run_verification(bad))


def test_mixed_tax_type_caught():
    docs = [_doc("mixed.pdf", "SALES_INVOICE",
                 taxable_amount=100000, cgst_amount=9000, sgst_amount=9000,
                 igst_amount=18000, total_amount=136000)]
    assert "TAX_TYPE_MIXED" in _cats(run_verification(docs))


def test_unequal_cgst_sgst_split_caught():
    docs = [_doc("split.pdf", "SALES_INVOICE",
                 taxable_amount=100000, cgst_amount=10000, sgst_amount=8000,
                 igst_amount=0, total_amount=118000)]
    assert "CGST_SGST_SPLIT_UNEQUAL" in _cats(run_verification(docs))


def test_gstr1_under_reporting_caught():
    docs = [
        _doc("inv.pdf", "SALES_INVOICE",
             taxable_amount=150000, cgst_amount=13500, sgst_amount=13500,
             igst_amount=0, total_amount=177000),
        _doc("gstr1.pdf", "GSTR_1",
             total_taxable_value=145000, total_tax=26100),
    ]
    cats = _cats(run_verification(docs))
    assert "GST_SALES_MISMATCH" in cats
    assert "GST_TAX_MISMATCH" in cats


def test_itc_mismatch_caught():
    docs = [
        _doc("pinv.pdf", "PURCHASE_INVOICE",
             taxable_amount=80000, cgst_amount=7200, sgst_amount=7200,
             igst_amount=0, total_amount=94400, itc_eligible=True),
        _doc("gstr3b.pdf", "GSTR_3B",
             itc_claimed_cgst=6000, itc_claimed_sgst=6000, itc_claimed_igst=0),
    ]
    assert "ITC_CLAIM_MISMATCH" in _cats(run_verification(docs))


def test_tds_deposit_mismatch_caught():
    docs = [_doc("tds.pdf", "TDS_CERTIFICATE",
                 tds_deducted=15000, tds_deposited=14500)]
    assert "TDS_DEPOSIT_MISMATCH" in _cats(run_verification(docs))


def test_bank_balance_mismatch_caught():
    docs = [_doc("bank.pdf", "BANK_STATEMENT",
                 opening_balance=200000, total_credits=500000,
                 total_debits=300000, closing_balance=390000)]
    assert "BANK_BALANCE_MISMATCH" in _cats(run_verification(docs))


def test_every_finding_carries_rule_ref():
    docs = [_doc("bad.pdf", "SALES_INVOICE",
                 taxable_amount=100000, cgst_amount=4000, sgst_amount=4000,
                 igst_amount=0, total_amount=120000)]
    for d in run_verification(docs):
        assert d.rule_ref, f"{d.category} has no rule_ref"
