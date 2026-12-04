"""
Golden rule test: the 50-transaction seeded dataset must produce
8/8 planted mismatches caught (with the right check IDs) and
zero false failures on the clean transactions.
"""
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
VOUCH_DIR = ROOT / "sample_data" / "vouching"

# TXN042 duplicates TXN041's invoice number, so BOTH legitimately fail the
# duplicate check (a CA must investigate both sides of a duplicate).
SEEDED = {13, 19, 24, 31, 37, 42, 46, 50}
EXPECTED_FAILS = SEEDED | {41}

# planted error → the check that must catch it
EXPECTED_CHECKS = {
    13: "GST_SR_MISMATCH",
    19: "PO_SO_AMT_MISMATCH",
    24: "DC_QTY_EXCESS",
    31: "INVOICE_MISSING_GSTR1",
    37: "GSTIN_MISMATCH",
    42: "DUPLICATE_INVOICE_NO",
    46: "SR_TAXABLE_MISMATCH",
    50: "TIMING_MISMATCH",
}


@pytest.fixture(scope="module")
def results():
    if not (VOUCH_DIR / "PO_Data.csv").exists():
        subprocess.run(
            [sys.executable, str(VOUCH_DIR / "generate_data.py")],
            check=True, cwd=str(VOUCH_DIR),
        )
    from src.vouching.matcher import run_vouching
    dfs = {
        name: pd.read_csv(VOUCH_DIR / f"{name}.csv")
        for name in ["PO_Data", "SO_Data", "DC_Data", "Invoice_Data",
                     "Sales_Register", "GSTR1_Data"]
    }
    return run_vouching(
        dfs["PO_Data"], dfs["SO_Data"], dfs["DC_Data"],
        dfs["Invoice_Data"], dfs["Sales_Register"], dfs["GSTR1_Data"],
    )


def test_all_50_transactions_processed(results):
    assert len(results) == 50


def test_all_8_seeded_errors_caught(results):
    by_seq = {r.seq: r for r in results}
    for seq, check in EXPECTED_CHECKS.items():
        r = by_seq[seq]
        checks_fired = {i.check for i in r.issues}
        assert r.status == "FAIL", f"TXN{seq:03d} should FAIL (planted {check})"
        assert check in checks_fired, (
            f"TXN{seq:03d}: expected {check}, got {checks_fired or 'nothing'}"
        )


def test_zero_false_failures_on_clean_transactions(results):
    false_fails = [
        r for r in results
        if r.status == "FAIL" and r.seq not in EXPECTED_FAILS
    ]
    assert not false_fails, (
        "Clean transactions flagged: "
        + ", ".join(f"TXN{r.seq:03d}({[i.check for i in r.issues]})" for r in false_fails)
    )


def test_duplicate_flags_both_sides(results):
    """TXN041 and TXN042 share an invoice number — both must be flagged."""
    by_seq = {r.seq: r for r in results}
    for seq in (41, 42):
        assert "DUPLICATE_INVOICE_NO" in {i.check for i in by_seq[seq].issues}


def test_every_planted_error_is_high_or_medium(results):
    by_seq = {r.seq: r for r in results}
    for seq in EXPECTED_CHECKS:
        sevs = {i.severity for i in by_seq[seq].issues}
        assert sevs & {"HIGH", "MEDIUM"}, f"TXN{seq:03d} has no HIGH/MEDIUM issue"
