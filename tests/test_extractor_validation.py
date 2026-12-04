"""
Extractor post-validation tests — pure functions, no model needed.
The rule: LLM output that fails validation is discarded, never 'fixed'.
"""
from src.ingestion.extractor import parse_model_json, validate_fields, _num, _relevant_excerpt
from src.llm.local import strip_think, strip_fences


def test_strip_think_removes_deepseek_reasoning():
    raw = "<think>Let me reason about this...</think>\n{\"a\": 1}"
    assert strip_think(raw).strip() == '{"a": 1}'


def test_strip_think_handles_unclosed_tag():
    raw = '{"a": 1}\n<think>trailing reasoning that never closes'
    assert strip_think(raw).strip() == '{"a": 1}'


def test_strip_fences():
    raw = '```json\n{"a": 1}\n```'
    assert strip_fences(raw) == '{"a": 1}'


def test_parse_model_json_tolerates_prose():
    raw = 'Here is the JSON you asked for:\n{"invoice_number": "INV-1"}\nHope that helps!'
    assert parse_model_json(raw) == {"invoice_number": "INV-1"}


def test_parse_model_json_rejects_garbage():
    assert parse_model_json("no json here at all") is None
    assert parse_model_json("[1, 2, 3]") is None  # must be an object


def test_validate_fields_enforces_schema():
    schema = {"invoice_number": "string", "taxable_amount": "number",
              "itc_eligible": "boolean"}
    parsed = {
        "invoice_number": "  INV-42 ",
        "taxable_amount": "₹1,50,000.50",
        "itc_eligible": "yes",
        "hallucinated_extra_field": "should vanish",
    }
    out = validate_fields(parsed, schema)
    assert out == {"invoice_number": "INV-42",
                   "taxable_amount": 150000.50,
                   "itc_eligible": True}


def test_unparseable_number_becomes_zero_never_guessed():
    assert _num("about ninety thousand") == 0.0
    assert _num(None) == 0.0
    assert _num("Rs. 90,000") == 90000.0


def test_missing_keys_null_not_invented():
    schema = {"seller_gstin": "string 15-char GSTIN", "total_amount": "number"}
    out = validate_fields({}, schema)
    assert out == {"seller_gstin": None, "total_amount": 0.0}


def test_relevant_excerpt_keeps_short_text_whole():
    short = "TAX INVOICE\nTotal: 1000"
    assert _relevant_excerpt(short) == short


def test_relevant_excerpt_keeps_head_and_tail_of_long_text():
    long_text = ("HEADER " * 1000) + "Closing Balance: 61800.00"
    excerpt = _relevant_excerpt(long_text, head=50, tail=50)
    assert excerpt.startswith("HEADER")
    assert excerpt.endswith("Closing Balance: 61800.00")
    assert "...(middle omitted)..." in excerpt
    assert len(excerpt) < len(long_text)
