"""
Tax rules & thresholds loader.

All rates and tolerances live in config/tax_rules.yaml — never in code.
If the YAML (or PyYAML) is missing, safe defaults keep the app running,
but the file is the source of truth.
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "tax_rules.yaml"

_DEFAULTS: dict = {
    "gst_slabs": [0, 5, 12, 18, 28, 40],
    "rounding_tolerance_inr": 1,
    "invoice_math_tolerance_inr": 2,
    "qty_tolerance": 0.5,
    "tds_sections": {
        "194C": {"rate": 1, "rate_company": 2},
        "194J": {"rate": 10},
        "194H": {"rate": 2},
        "194I": {"rate": 10},
    },
    "bank_match_window_days": 45,
}

_cache: dict | None = None


def tax_rules() -> dict:
    global _cache
    if _cache is not None:
        return _cache
    rules = dict(_DEFAULTS)
    try:
        import yaml  # optional dependency
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
        rules.update({k: v for k, v in loaded.items() if v is not None})
    except (ImportError, FileNotFoundError, Exception):
        pass  # defaults keep the app alive; YAML remains source of truth
    _cache = rules
    return rules


def money_tolerance() -> Decimal:
    return Decimal(str(tax_rules()["rounding_tolerance_inr"]))


def invoice_math_tolerance() -> Decimal:
    return Decimal(str(tax_rules()["invoice_math_tolerance_inr"]))


def qty_tolerance() -> Decimal:
    return Decimal(str(tax_rules()["qty_tolerance"]))


def gst_slabs() -> list[Decimal]:
    return [Decimal(str(s)) for s in tax_rules()["gst_slabs"]]
