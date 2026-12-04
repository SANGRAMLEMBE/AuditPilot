"""
Field extraction — local LLM (Ollama) with strict post-validation.

Rules (from the Operating Manual):
- temperature 0, JSON-only output
- every value is validated in code after the model responds
- values that fail validation become null/0 — never "fixed", never fabricated
- if the model is unavailable, return {"error": ...} so the UI can say so
"""
import json
from decimal import Decimal, InvalidOperation
from typing import Any

from src.llm.local import generate, strip_fences

_SCHEMAS: dict[str, dict[str, str]] = {
    "SALES_INVOICE": {
        "invoice_number": "string",
        "invoice_date": "string DD/MM/YYYY",
        "seller_name": "string",
        "seller_gstin": "string 15-char GSTIN",
        "buyer_name": "string",
        "buyer_gstin": "string 15-char GSTIN",
        "taxable_amount": "number",
        "cgst_amount": "number",
        "sgst_amount": "number",
        "igst_amount": "number",
        "total_amount": "number",
        "hsn_sac_code": "string",
    },
    "PURCHASE_INVOICE": {
        "invoice_number": "string",
        "invoice_date": "string DD/MM/YYYY",
        "vendor_name": "string",
        "vendor_gstin": "string 15-char GSTIN",
        "taxable_amount": "number",
        "cgst_amount": "number",
        "sgst_amount": "number",
        "igst_amount": "number",
        "total_amount": "number",
        "itc_eligible": "boolean",
    },
    "GSTR_1": {
        "gstin": "string",
        "period": "string e.g. Apr-2024",
        "total_taxable_value": "number",
        "total_cgst": "number",
        "total_sgst": "number",
        "total_igst": "number",
        "total_tax": "number",
        "invoice_count": "number",
    },
    "GSTR_3B": {
        "gstin": "string",
        "period": "string",
        "outward_taxable_supplies": "number",
        "outward_tax_cgst": "number",
        "outward_tax_sgst": "number",
        "outward_tax_igst": "number",
        "itc_claimed_igst": "number",
        "itc_claimed_cgst": "number",
        "itc_claimed_sgst": "number",
        "net_tax_payable": "number",
        "tax_paid": "number",
    },
    "BANK_STATEMENT": {
        "account_number": "string",
        "account_holder": "string",
        "bank_name": "string",
        "period_from": "string",
        "period_to": "string",
        "opening_balance": "number",
        "closing_balance": "number",
        "total_credits": "number",
        "total_debits": "number",
        "transaction_count": "number",
    },
    "TDS_CERTIFICATE": {
        "form_type": "string Form 16 or Form 16A",
        "deductor_name": "string",
        "deductor_tan": "string",
        "deductee_name": "string",
        "deductee_pan": "string",
        "assessment_year": "string",
        "gross_amount": "number",
        "tds_deducted": "number",
        "tds_deposited": "number",
    },
}

_SYSTEM = (
    "You are a precise financial document data extractor for Indian CA firms. "
    "Copy values EXACTLY as printed — do not calculate, infer, or fill missing values. "
    "Use null for missing strings, 0 for missing numbers. "
    "Amounts: digits and decimal point only — strip currency symbols and commas. "
    "Return ONLY valid JSON, no markdown fences, no explanation, no reasoning."
)


def extract_fields(text: str, doc_type: str) -> dict[str, Any]:
    schema = _SCHEMAS.get(doc_type)
    if not schema:
        return {}

    schema_lines = "\n".join(f'  "{k}": <{v}>' for k, v in schema.items())
    doc_text = _relevant_excerpt(text)
    prompt = (
        f"Extract fields from this {doc_type.replace('_', ' ')} document.\n"
        f"Return a JSON object with exactly these keys:\n{{\n{schema_lines}\n}}\n\n"
        f"Document text:\n{doc_text}"
    )

    raw = generate(prompt, system=_SYSTEM, max_tokens=1536)
    if not raw:
        return {"error": "Local model unavailable — is Ollama running? (rule-based checks still work)"}

    parsed = parse_model_json(raw)
    if parsed is None:
        # one bounded retry with a shorter, more emphatic instruction —
        # helps when the model produced stray prose around otherwise-fine JSON
        raw_retry = generate(
            f"Reply with ONLY a JSON object, nothing else — no words before or after it.\n{prompt}",
            system=_SYSTEM, max_tokens=1536,
        )
        parsed = parse_model_json(raw_retry) if raw_retry else None
        if parsed is None:
            return {"error": "Could not parse JSON from model response"}

    return validate_fields(parsed, schema)


def _relevant_excerpt(text: str, head: int = 3000, tail: int = 1500) -> str:
    """
    Keep the document's opening (header/parties/first values) and its
    closing lines (totals/closing balance are frequently at the end of
    bank statements and registers) rather than a blind head-only cutoff,
    which was starving small local models of the exact summary numbers
    they needed.
    """
    if len(text) <= head + tail:
        return text
    return text[:head] + "\n...(middle omitted)...\n" + text[-tail:]


# ── validation helpers (pure functions — unit tested) ───────────────────────

def parse_model_json(raw: str) -> dict | None:
    """Strip fences / stray text and parse. None on failure."""
    t = strip_fences(raw)
    # tolerate leading/trailing prose: take the outermost {...} span
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        obj = json.loads(t[start:end + 1])
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def validate_fields(parsed: dict, schema: dict[str, str]) -> dict[str, Any]:
    """
    Enforce the schema on model output:
    - only schema keys survive (model can't add fields)
    - numbers must parse as Decimal after stripping ₹/Rs./commas → else 0
    - booleans coerced from common variants
    - strings trimmed; empty/'null' → None
    A value that fails validation is nulled, never guessed.
    """
    out: dict[str, Any] = {}
    for key, spec in schema.items():
        v = parsed.get(key)
        if spec.startswith("number"):
            out[key] = _num(v)
        elif spec.startswith("boolean"):
            out[key] = _bool(v)
        else:
            out[key] = _str(v)
    return out


def _num(v: Any) -> float:
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("₹", "").replace("Rs.", "").replace("Rs", "")
    s = s.replace(",", "").replace(" ", "")
    if s in ("", "null", "None", "-"):
        return 0.0
    try:
        return float(Decimal(s))
    except (InvalidOperation, ValueError):
        return 0.0


def _bool(v: Any) -> bool | None:
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "yes", "1", "eligible"):
        return True
    if s in ("false", "no", "0", "ineligible", "blocked"):
        return False
    return None


def _str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s if s and s.lower() not in ("null", "none", "n/a") else None
