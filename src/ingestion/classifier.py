from typing import Tuple

from src.llm.local import generate

DOC_TYPES = [
    "SALES_INVOICE",
    "PURCHASE_INVOICE",
    "GSTR_1",
    "GSTR_3B",
    "BANK_STATEMENT",
    "TDS_CERTIFICATE",
    "PAYMENT_VOUCHER",
    "EXPENSE_RECEIPT",
    "BALANCE_SHEET",
    "PNL_STATEMENT",
    "UNKNOWN",
]

# keyword → (doc_type, weight)
_RULES: dict[str, list[tuple[str, str]]] = {
    "gstr-1":               [("GSTR_1", "strong")],
    "gstr1":                [("GSTR_1", "strong")],
    "outward supplies":     [("GSTR_1", "strong")],
    "b2b invoices":         [("GSTR_1", "medium")],
    "gstr-3b":              [("GSTR_3B", "strong")],
    "gstr3b":               [("GSTR_3B", "strong")],
    "monthly return":       [("GSTR_3B", "medium")],
    "itc available":        [("GSTR_3B", "medium")],
    "account statement":    [("BANK_STATEMENT", "strong")],
    "bank statement":       [("BANK_STATEMENT", "strong")],
    "opening balance":      [("BANK_STATEMENT", "medium")],
    "closing balance":      [("BANK_STATEMENT", "medium")],
    "form 16":              [("TDS_CERTIFICATE", "strong")],
    "form 16a":             [("TDS_CERTIFICATE", "strong")],
    "tds certificate":      [("TDS_CERTIFICATE", "strong")],
    "tax deducted at source": [("TDS_CERTIFICATE", "strong")],
    "tan no":               [("TDS_CERTIFICATE", "medium")],
    "tax invoice":          [("SALES_INVOICE", "strong")],
    "sold to":              [("SALES_INVOICE", "medium")],
    "purchase invoice":     [("PURCHASE_INVOICE", "strong")],
    "purchased from":       [("PURCHASE_INVOICE", "medium")],
    "payment voucher":      [("PAYMENT_VOUCHER", "strong")],
    "paid to":              [("PAYMENT_VOUCHER", "medium")],
    "balance sheet":        [("BALANCE_SHEET", "strong")],
    "balancesheet":         [("BALANCE_SHEET", "medium")],   # filename fallback: "Balancesheet.pdf"
    "equity and liabilities": [("BALANCE_SHEET", "medium")],
    "statement of profit and loss": [("PNL_STATEMENT", "strong")],
    "profit and loss account": [("PNL_STATEMENT", "strong")],
    "profit and loss":      [("PNL_STATEMENT", "strong")],
    "profit & loss":        [("PNL_STATEMENT", "strong")],
    "pandl":                [("PNL_STATEMENT", "medium")],   # filename fallback: "PandL.xlsx"
}


def classify_document(text: str, filename: str) -> Tuple[str, float]:
    t = text.lower()
    fn = filename.lower()

    scores: dict[str, int] = {}
    for keyword, mappings in _RULES.items():
        if keyword in t or keyword.replace("-", "") in fn:
            for doc_type, weight in mappings:
                scores[doc_type] = scores.get(doc_type, 0) + (2 if weight == "strong" else 1)

    if scores:
        best = max(scores, key=lambda k: scores[k])
        score = scores[best]
        if score >= 4:
            return best, 0.95
        if score >= 2:
            return best, 0.85
        return best, 0.70

    return _llm_classify(text, filename)


def _llm_classify(text: str, filename: str) -> Tuple[str, float]:
    """
    Local LLM fallback (Ollama, temperature 0, localhost only).
    Output is validated against the DOC_TYPES enum — anything the model
    says that isn't a known type becomes UNKNOWN. The LLM never invents.
    """
    prompt = (
        f"You classify Indian financial documents for a CA firm.\n"
        f"Classify into EXACTLY ONE of these types:\n"
        f"{', '.join(DOC_TYPES)}\n\n"
        f"Signals: GSTR-1 mentions outward supplies/B2B invoices; GSTR-3B mentions "
        f"monthly return/ITC; tax invoices have GSTIN + CGST/SGST/IGST lines; bank "
        f"statements have opening/closing balance columns; Form 16/16A mention TDS and TAN.\n\n"
        f"Filename: {filename}\n"
        f"Text (first 2000 chars):\n{text[:2000]}\n\n"
        "Reply with ONLY the type name, nothing else. If unsure, reply UNKNOWN."
    )
    raw = generate(prompt, max_tokens=30)
    if not raw:
        return "UNKNOWN", 0.50

    result = raw.strip().split()[0].upper().replace("-", "_") if raw.strip() else ""
    # validate against enum — never trust free-form model output
    if result in DOC_TYPES:
        return result, 0.75
    for dt in DOC_TYPES:  # tolerate minor decoration, e.g. "TYPE: GSTR_1."
        if dt != "UNKNOWN" and dt in raw.upper().replace("-", "_"):
            return dt, 0.70
    return "UNKNOWN", 0.50
