"""
Rule-based classifier tests — these snippets must classify WITHOUT
touching the LLM (score >= 2 → confidence >= 0.85 proves rules decided).
"""
from src.ingestion.classifier import classify_document


CASES = [
    ("GSTR-1 return for April. Details of outward supplies of goods. B2B invoices section.",
     "gstr1_apr.pdf", "GSTR_1"),
    ("Form GSTR-3B monthly return. ITC available on inward supplies.",
     "gstr3b.pdf", "GSTR_3B"),
    ("HDFC Bank account statement. Opening balance 2,00,000. Closing balance 4,00,000.",
     "statement.pdf", "BANK_STATEMENT"),
    ("FORM 16A — TDS certificate. Tax deducted at source under section 194J. TAN NO: MUMX12345A.",
     "form16a.pdf", "TDS_CERTIFICATE"),
    ("TAX INVOICE. Sold to: Alpha Traders. GSTIN 27AAAAA1111A1Z5. CGST 9% SGST 9%.",
     "invoice_001.pdf", "SALES_INVOICE"),
    ("Purchase invoice. Purchased from: Steel Suppliers Ltd. Input tax credit eligible.",
     "purchase_034.pdf", "PURCHASE_INVOICE"),
    ("Payment voucher no. PV-88. Paid to: Ram Transport for freight charges.",
     "voucher.pdf", "PAYMENT_VOUCHER"),
]


def test_rules_classify_common_docs_without_llm():
    for text, filename, expected in CASES:
        dtype, conf = classify_document(text, filename)
        assert dtype == expected, f"{filename}: got {dtype}, want {expected}"
        assert conf >= 0.85, f"{filename}: rules should decide (conf {conf})"


def test_gibberish_does_not_get_a_confident_type():
    dtype, conf = classify_document("lorem ipsum dolor sit amet", "random.txt")
    # LLM fallback may or may not be running; either way we must not see a
    # confident wrong answer from rules
    assert conf <= 0.80
