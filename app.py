import io
import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="AuditPilot — AI Co-Pilot for CA Firms",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* 100% offline — no external fonts, no CDN. System font stack. */
html, body, [class*="css"] { font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif; }

.hero {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    padding: 2.5rem 2rem;
    border-radius: 16px;
    text-align: center;
    color: white;
    margin-bottom: 1.5rem;
}
.hero h1 { font-size: 2.6rem; font-weight: 700; margin: 0; }
.hero p  { font-size: 1.1rem; opacity: 0.85; margin: 0.4rem 0 0; }

.stat-box {
    background: white;
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
    box-shadow: 0 2px 10px rgba(0,0,0,0.08);
    border-top: 4px solid #302b63;
}
.stat-box .num  { font-size: 2rem; font-weight: 700; color: #302b63; }
.stat-box .lbl  { font-size: 0.85rem; color: #666; margin-top: 0.2rem; }

.disc-high, .disc-medium, .disc-low { padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; color:#1a1a1a; }
.disc-high   { background:#fff0f0; border-left:5px solid #e53935; }
.disc-medium { background:#fffbf0; border-left:5px solid #fb8c00; }
.disc-low    { background:#f0fff4; border-left:5px solid #43a047; }
.disc-high *, .disc-medium *, .disc-low * { color:#1a1a1a !important; }

.badge-high   { background:#e53935; color:white !important; padding:2px 8px; border-radius:12px; font-size:0.78rem; font-weight:600; }
.badge-medium { background:#fb8c00; color:white !important; padding:2px 8px; border-radius:12px; font-size:0.78rem; font-weight:600; }
.badge-low    { background:#43a047; color:white !important; padding:2px 8px; border-radius:12px; font-size:0.78rem; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# ALL FUNCTIONS — defined before any UI code that calls them
# ═══════════════════════════════════════════════════════════════════════════

def _process_uploaded(uploaded_files):
    from src.ingestion.ocr import extract_text
    from src.ingestion.classifier import classify_document
    from src.ingestion.extractor import extract_fields
    from src.verification.engine import run_verification

    bar  = st.progress(0)
    msg  = st.empty()
    docs = []
    n    = len(uploaded_files)

    for i, f in enumerate(uploaded_files):
        msg.text(f"[{i+1}/{n}] Extracting text from {f.name}...")
        raw  = f.read()
        text = extract_text(raw, f.name)

        msg.text(f"[{i+1}/{n}] Classifying {f.name}...")
        dtype, conf = classify_document(text, f.name)

        msg.text(f"[{i+1}/{n}] Extracting fields from {f.name}...")
        fields = extract_fields(text, dtype) if dtype != "UNKNOWN" else {}

        docs.append({
            "filename":   f.name,
            "type":       dtype,
            "confidence": conf,
            "fields":     fields,
            "status":     "Processed" if dtype != "UNKNOWN" else "Unknown type",
        })
        bar.progress((i + 1) / n)

    msg.text("Running cross-verification checks...")
    from src.verification.engine import run_verification
    discs = run_verification(docs)

    st.session_state["processed_docs"] = docs
    st.session_state["discrepancies"]  = discs

    bar.progress(1.0)
    msg.empty()

    high = len([d for d in discs if d.severity == "HIGH"])
    if discs:
        st.warning(f"⚠️ {len(discs)} discrepancies found ({high} high severity). Check the **Results** tab.")
    else:
        st.success(f"✅ All {n} documents processed. No discrepancies found!")


def _load_demo():
    """Inject pre-built demo data — no API key required."""
    docs = [
        {
            "filename": "Sales_Invoice_001.pdf",
            "type": "SALES_INVOICE",
            "confidence": 0.95,
            "status": "Processed",
            "fields": {
                "invoice_number": "INV-2024-001",
                "invoice_date": "05/04/2024",
                "seller_name": "ABC Manufacturing Pvt Ltd",
                "seller_gstin": "27AABCA1234C1Z5",
                "buyer_name": "XYZ Traders Ltd",
                "buyer_gstin": "29AAXYZ5678D1Z3",
                "taxable_amount": 100000,
                "cgst_amount": 9000,
                "sgst_amount": 9000,
                "igst_amount": 0,
                "total_amount": 118000,
                "hsn_sac_code": "8471",
            },
        },
        {
            "filename": "Sales_Invoice_002.pdf",
            "type": "SALES_INVOICE",
            "confidence": 0.95,
            "status": "Processed",
            "fields": {
                "invoice_number": "INV-2024-002",
                "invoice_date": "18/04/2024",
                "seller_name": "ABC Manufacturing Pvt Ltd",
                "seller_gstin": "27AABCA1234C1Z5",
                "buyer_name": "PQR Enterprises",
                "buyer_gstin": "27AAPQR9012E1Z1",
                "taxable_amount": 50000,
                "cgst_amount": 4500,
                "sgst_amount": 4500,
                "igst_amount": 0,
                "total_amount": 59000,
                "hsn_sac_code": "8471",
            },
        },
        {
            "filename": "GSTR1_Apr2024.xlsx",
            "type": "GSTR_1",
            "confidence": 0.92,
            "status": "Processed",
            "fields": {
                "gstin": "27AABCA1234C1Z5",
                "period": "Apr-2024",
                "total_taxable_value": 145000,  # under-reported vs invoices
                "total_cgst": 13050,
                "total_sgst": 13050,
                "total_igst": 0,
                "total_tax": 26100,
                "invoice_count": 2,
            },
        },
        {
            "filename": "Purchase_Invoice_Vendor.pdf",
            "type": "PURCHASE_INVOICE",
            "confidence": 0.90,
            "status": "Processed",
            "fields": {
                "invoice_number": "VEND-INV-456",
                "invoice_date": "10/04/2024",
                "vendor_name": "Raw Materials Suppliers Co.",
                "vendor_gstin": "24AARMS3456F1Z8",
                "taxable_amount": 80000,
                "cgst_amount": 7200,
                "sgst_amount": 7200,
                "igst_amount": 0,
                "total_amount": 94400,
                "itc_eligible": True,
            },
        },
        {
            "filename": "GSTR3B_Apr2024.xlsx",
            "type": "GSTR_3B",
            "confidence": 0.93,
            "status": "Processed",
            "fields": {
                "gstin": "27AABCA1234C1Z5",
                "period": "Apr-2024",
                "outward_taxable_supplies": 150000,
                "outward_tax_cgst": 13500,
                "outward_tax_sgst": 13500,
                "outward_tax_igst": 0,
                "itc_claimed_igst": 0,
                "itc_claimed_cgst": 6000,   # under-claimed ITC
                "itc_claimed_sgst": 6000,
                "net_tax_payable": 15000,
                "tax_paid": 15000,
            },
        },
        {
            "filename": "Bank_Statement_Apr2024.pdf",
            "type": "BANK_STATEMENT",
            "confidence": 0.88,
            "status": "Processed",
            "fields": {
                "account_number": "XXXX-XXXX-7823",
                "account_holder": "ABC Manufacturing Pvt Ltd",
                "bank_name": "State Bank of India",
                "period_from": "01/04/2024",
                "period_to": "30/04/2024",
                "opening_balance": 200000,
                "closing_balance": 282600,
                "total_credits": 177000,
                "total_debits": 94400,
                "transaction_count": 18,
            },
        },
        {
            "filename": "TDS_Certificate_Form16A.pdf",
            "type": "TDS_CERTIFICATE",
            "confidence": 0.91,
            "status": "Processed",
            "fields": {
                "form_type": "Form 16A",
                "deductor_name": "XYZ Traders Ltd",
                "deductor_tan": "MUMX12345A",
                "deductee_name": "ABC Manufacturing Pvt Ltd",
                "deductee_pan": "AABCA1234C",
                "assessment_year": "2024-25",
                "gross_amount": 100000,
                "tds_deducted": 15000,
                "tds_deposited": 14500,   # deposited less than deducted
            },
        },
    ]

    from src.verification.engine import run_verification
    st.session_state["processed_docs"] = docs
    st.session_state["discrepancies"]  = run_verification(docs)


def _render_documents(docs: list):
    for doc in docs:
        conf     = doc.get("confidence", 0)
        icon     = "✅" if conf >= 0.85 else "⚠️" if conf >= 0.65 else "❓"
        raw_flds = doc.get("fields") or {}
        label    = f"{icon} **{doc['filename']}**  —  {doc['type'].replace('_', ' ')}  ({conf:.0%} confidence)"
        with st.expander(label):
            if "error" in raw_flds:
                st.info(
                    "🤖 Document type identified correctly, but the local AI model "
                    "couldn't extract structured fields from it (small local models "
                    "sometimes struggle with long or noisy documents). "
                    "Rule-based checks are unaffected — this only limits field-level detail for this file."
                )
                continue
            fields = {k: v for k, v in raw_flds.items()
                      if v not in (None, 0, "", "null")}
            if not fields:
                st.caption("No structured fields extracted.")
                continue
            items = list(fields.items())
            col1, col2 = st.columns(2)
            mid = (len(items) + 1) // 2
            with col1:
                for k, v in items[:mid]:
                    st.markdown(f"**{k.replace('_', ' ').title()}:** {_fmt_val(k, v)}")
            with col2:
                for k, v in items[mid:]:
                    st.markdown(f"**{k.replace('_', ' ').title()}:** {_fmt_val(k, v)}")


def _render_discrepancies(discs: list):
    if not discs:
        st.success("✅ All cross-verification checks passed. No discrepancies found.")
        return

    icons = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}
    css   = {"HIGH": "disc-high", "MEDIUM": "disc-medium", "LOW": "disc-low"}
    badge = {"HIGH": "badge-high", "MEDIUM": "badge-medium", "LOW": "badge-low"}

    for d in discs:
        cls = css.get(d.severity, "disc-low")
        b   = badge.get(d.severity, "badge-low")
        ic  = icons.get(d.severity, "⚪")
        st.markdown(f"""
<div class="{cls}">
  <strong>{ic} {d.category.replace('_', ' ')}</strong>
  &nbsp;<span class="{b}">{d.severity}</span><br/>
  {d.description}<br/>
  <small>📌 <b>Expected:</b> {d.expected} &nbsp;|&nbsp; <b>Found:</b> {d.found}</small><br/>
  <small>📎 Files: {', '.join(d.documents_involved)}</small>
</div>
""", unsafe_allow_html=True)


def _fmt_val(key: str, val) -> str:
    money_keys = {
        "taxable_amount", "cgst_amount", "sgst_amount", "igst_amount", "total_amount",
        "tds_deducted", "tds_deposited", "gross_amount", "opening_balance",
        "closing_balance", "total_credits", "total_debits", "net_tax_payable",
        "tax_paid", "itc_claimed_igst", "itc_claimed_cgst", "itc_claimed_sgst",
        "total_taxable_value", "total_tax",
    }
    if key in money_keys:
        try:
            return f"Rs.{float(val):,.2f}"
        except (TypeError, ValueError):
            pass
    return str(val)


# ── Vouching helpers ───────────────────────────────────────────────────────

VOUCH_FILES = ["PO_Data", "SO_Data", "DC_Data", "Invoice_Data", "Sales_Register", "GSTR1_Data"]


def _load_vouching_demo():
    import pandas as pd
    base = Path("sample_data/vouching")
    dfs  = {}
    for sheet in VOUCH_FILES:
        p = base / f"{sheet}.csv"
        if p.exists():
            dfs[sheet] = pd.read_csv(p)
    if len(dfs) == 6:
        _run_vouching(dfs)
    else:
        st.error("Demo CSV files not found. Run: python sample_data/vouching/generate_data.py")


def _run_vouching_from_uploads(uploads: dict):
    from src.vouching.loader import load_sheet, TableParseError
    dfs = {}
    for sheet, f in uploads.items():
        raw = f.read()
        try:
            dfs[sheet] = load_sheet(raw, f.name, sheet)
        except TableParseError as e:
            st.error(f"⚠️ Could not load **{sheet}**: {e}")
            return
    _run_vouching(dfs)


def _run_vouching(dfs: dict):
    from src.vouching.matcher import run_vouching
    with st.spinner("Running chain matching across all 6 documents..."):
        try:
            results = run_vouching(
                dfs["PO_Data"], dfs["SO_Data"], dfs["DC_Data"],
                dfs["Invoice_Data"], dfs["Sales_Register"], dfs["GSTR1_Data"],
            )
        except Exception as e:
            st.error(
                "⚠️ Chain matching failed — one of the files likely has an "
                f"unexpected value in a key column (e.g. blank PO/SO/Invoice number). "
                f"Details: {e}"
            )
            return
    st.session_state["vouch_results"] = results
    st.session_state["vouch_dfs"]     = dfs


def _render_vouching_results():
    results = st.session_state["vouch_results"]
    pass_r  = [r for r in results if r.status == "PASS"]
    fail_r  = [r for r in results if r.status == "FAIL"]
    high_r  = [r for r in fail_r if any(i.severity == "HIGH" for i in r.issues)]

    st.markdown("---")
    st.markdown("### Vouching Results")
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="stat-box"><div class="num">{len(results)}</div><div class="lbl">Transactions</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="stat-box"><div class="num" style="color:#43a047">{len(pass_r)}</div><div class="lbl">Fully Verified</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="stat-box"><div class="num" style="color:#e53935">{len(fail_r)}</div><div class="lbl">Exceptions Found</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="stat-box"><div class="num" style="color:#e53935">{len(high_r)}</div><div class="lbl">High Risk</div></div>', unsafe_allow_html=True)
    st.markdown("")

    sub_all, sub_fail, sub_report = st.tabs(["All Transactions", "Exceptions Only", "Download Report"])

    with sub_all:
        _render_txn_table(results, show_all=True)

    with sub_fail:
        if not fail_r:
            st.success("No exceptions found — all transactions verified cleanly.")
        else:
            _render_txn_table(fail_r, show_all=False)

    with sub_report:
        if st.button("Generate Vouching Report (.xlsx)", type="primary", key="gen_vouch_report"):
            from src.reporting.generator import generate_vouching_report
            report = generate_vouching_report(results)
            st.download_button(
                "Download Vouching Report",
                data=report,
                file_name=f"Vouching_Report_{time.strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="dl_vouch_report",
            )


def _render_txn_table(results, show_all: bool):
    for r in results:
        if r.status == "PASS":
            icon  = "✅"
            label = (f"{icon} **TXN{r.seq:03d}** — {r.customer}  |  "
                     f"Rs.{r.taxable_amt:,.0f}  |  {r.po_no} → {r.so_no} → {r.dc_no} → {r.invoice_no}")
        else:
            issue_summary = ", ".join(i.check.replace("_", " ") for i in r.issues)
            icon  = "🔴" if any(i.severity == "HIGH" for i in r.issues) else "🟡"
            label = f"{icon} **TXN{r.seq:03d}** — {r.customer}  |  Rs.{r.taxable_amt:,.0f}  |  {issue_summary}"

        if r.status == "PASS" and not show_all:
            continue

        with st.expander(label, expanded=(r.status == "FAIL")):
            cols6 = st.columns(6)
            for col, (stage, val) in zip(cols6, [
                ("PO", r.po_no), ("SO", r.so_no), ("DC", r.dc_no),
                ("Invoice", r.invoice_no),
                ("SR", f"VR{r.seq:03d}" if r.invoice_no != "N/A" else "N/A"),
                ("GSTR-1", r.invoice_no if r.invoice_no != "N/A" else "N/A"),
            ]):
                col.markdown(f"**{stage}**")
                col.markdown(val)

            if r.issues:
                st.markdown("**Issues found:**")
                for issue in r.issues:
                    sev_css = {
                        "HIGH": "disc-high", "MEDIUM": "disc-medium", "LOW": "disc-low"
                    }.get(issue.severity, "disc-low")
                    st.markdown(f"""
<div class="{sev_css}">
  <strong>{issue.check.replace('_', ' ')}</strong>
  <span class="badge-{issue.severity.lower()}">{issue.severity}</span><br/>
  {issue.description}<br/>
  <small><b>Expected:</b> {issue.expected} &nbsp;|&nbsp; <b>Found:</b> {issue.found}</small>
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# UI — sidebar
# ═══════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ⚙️ Local AI Engine")
    from src.llm.local import ollama_status
    _ollama_up, _ollama_info = ollama_status()
    if _ollama_up and " " not in _ollama_info:
        st.success(f"🟢 Ollama connected\n\nModel: `{_ollama_info}`")
    elif _ollama_up:
        st.warning(f"🟡 Ollama running — {_ollama_info}")
    else:
        st.error(f"🔴 {_ollama_info}")
    st.caption("100% offline — no data ever leaves this computer. "
               "Rule-based checks work even without the AI model.")

    st.markdown("---")
    st.markdown("### 📄 Supported Documents")
    st.markdown("""
- Sales / Purchase Invoices
- GSTR-1 / GSTR-3B Returns
- Bank Statements
- TDS Certificates (Form 16 / 16A)
- Payment Vouchers
""")
    st.markdown("### 📁 Supported Formats")
    st.markdown("PDF · Excel (.xlsx) · CSV · TXT")

    st.markdown("---")
    st.markdown("### 🏆 Hackathon Demo")
    if st.button("▶ Load Demo Data", use_container_width=True, type="secondary"):
        _load_demo()
        st.success("Demo data loaded! See Results tab.")


# ═══════════════════════════════════════════════════════════════════════════
# UI — hero + tabs
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("""
<div class="hero">
  <h1>🧾 AuditPilot</h1>
  <p>Offline AI Co-Pilot for CA Firms &nbsp;·&nbsp; Document Verification &nbsp;·&nbsp; Discrepancy Detection</p>
</div>
""", unsafe_allow_html=True)

tab_upload, tab_results, tab_report, tab_vouch = st.tabs([
    "📤 Upload & Process", "📊 Results", "📥 Download Report", "🔗 Sales Vouching"
])


# ═══════════════════════════════════════════════════════════════════════════
# TAB 1 — UPLOAD
# ═══════════════════════════════════════════════════════════════════════════

with tab_upload:
    st.markdown("### Upload Client Documents")
    st.caption("Upload a mixed batch of documents for one client period. AuditPilot will classify, extract, and cross-verify them automatically.")

    with st.expander("❓ What should I upload? (click to see examples)", expanded=True):
        st.markdown("""
No sorting needed — just drop everything in, AuditPilot classifies each file automatically.

| Upload this | What it looks like | Example file names |
|---|---|---|
| 🧾 Sales / Purchase Invoice | Tax invoice — GSTIN, item lines, CGST/SGST/IGST | `Invoice.pdf`, `Invoice (1).pdf` |
| 🏦 Bank Statement | Account statement — opening/closing balance | `BOM_Statement_....pdf` / `.xlsx` |
| 📊 Balance Sheet | Assets / Liabilities, "as at 31 March" | `Balance Sheet.pdf`, `Balancesheet.pdf` |
| 📈 Profit & Loss | Income & Expenditure / P&L account | `Profit and loss.pdf`, `PandL.xlsx` |
| 💳 Payment Voucher / Expense | Salary slip, rent receipt, utility/travel bill | `CEO Salary.pdf`, `Office Rent.pdf`, `Utility charges.pdf` |
| 📑 GSTR-1 / GSTR-3B | Monthly/quarterly GST return | `GSTR1_Apr2024.pdf` |
| 🧮 TDS Certificate | Form 16 / Form 16A | `Form16A_Q1.pdf` |

**⚠️ Don't upload:** Tally's internal company-data files (a numbered folder like `100000\\` full of `.1800` / `.TSF` / `.001` files — that's Tally's own database, not a document you can read) or `.docx` Word files (not supported yet — export to PDF first).

**Full cross-checking today works best with:** invoices + bank statement + GST returns + TDS certificates, uploaded together. Balance Sheet, P&L, and Payment Vouchers are recognized and filed correctly, but AuditPilot doesn't run cross-checks on them yet — that's on the roadmap.
        """)

    uploaded = st.file_uploader(
        "Drop files here or click to browse",
        accept_multiple_files=True,
        type=["pdf", "xlsx", "xls", "csv", "txt"],
    )

    if uploaded:
        st.success(f"{len(uploaded)} file(s) ready")
        cols = st.columns([4, 1, 1])
        cols[0].markdown("**File**"); cols[1].markdown("**Size**"); cols[2].markdown("**Ext**")
        st.divider()
        for f in uploaded:
            c = st.columns([4, 1, 1])
            c[0].text(f.name)
            c[1].text(f"{f.size/1024:.1f} KB")
            c[2].text(Path(f.name).suffix.upper())

        st.markdown("")
        if st.button("🚀 Process All Documents", type="primary", use_container_width=True):
            _process_uploaded(uploaded)


# ═══════════════════════════════════════════════════════════════════════════
# TAB 2 — RESULTS
# ═══════════════════════════════════════════════════════════════════════════

with tab_results:
    if "processed_docs" not in st.session_state:
        st.info("Upload documents and click **Process**, or use **Load Demo Data** from the sidebar.")
    else:
        docs  = st.session_state["processed_docs"]
        discs = st.session_state.get("discrepancies", [])
        high  = [d for d in discs if d.severity == "HIGH"]
        med   = [d for d in discs if d.severity == "MEDIUM"]

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(f'<div class="stat-box"><div class="num">{len(docs)}</div><div class="lbl">Documents Processed</div></div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="stat-box"><div class="num">{len(discs)}</div><div class="lbl">Total Discrepancies</div></div>', unsafe_allow_html=True)
        c3.markdown(f'<div class="stat-box"><div class="num" style="color:#e53935">{len(high)}</div><div class="lbl">High Severity</div></div>', unsafe_allow_html=True)
        c4.markdown(f'<div class="stat-box"><div class="num" style="color:#fb8c00">{len(med)}</div><div class="lbl">Medium Severity</div></div>', unsafe_allow_html=True)

        st.markdown("")
        sub1, sub2 = st.tabs(["📄 Extracted Documents", "⚠️ Discrepancies"])
        with sub1:
            _render_documents(docs)
        with sub2:
            _render_discrepancies(discs)


# ═══════════════════════════════════════════════════════════════════════════
# TAB 3 — DOWNLOAD REPORT
# ═══════════════════════════════════════════════════════════════════════════

with tab_report:
    if "processed_docs" not in st.session_state:
        st.info("Process documents first to generate a report.")
    else:
        docs  = st.session_state["processed_docs"]
        discs = st.session_state.get("discrepancies", [])
        st.markdown("### 📊 Generate Audit Report")
        st.markdown("""
The Excel report includes:
- **Summary** — document counts & discrepancy overview
- **Documents** — all extracted documents with key details
- **Discrepancies** — full list of findings with severity colour coding
- **Invoices** — all invoice data with GST breakdown
""")
        if st.button("📊 Generate Excel Report", type="primary", use_container_width=True):
            from src.reporting.generator import generate_excel_report
            with st.spinner("Generating report..."):
                report = generate_excel_report(docs, discs)
            st.download_button(
                label="⬇️ Download Report",
                data=report,
                file_name=f"AuditPilot_Report_{time.strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                type="primary",
            )


# ═══════════════════════════════════════════════════════════════════════════
# TAB 4 — SALES VOUCHING
# ═══════════════════════════════════════════════════════════════════════════

with tab_vouch:
    st.markdown("### Sales Vouching — 6-Document Chain Matching")
    st.caption(
        "For trading businesses: matches PO → SO → Delivery Challan → Invoice → "
        "Sales Register → GSTR-1 to detect all types of audit exceptions."
    )

    col_demo, col_info = st.columns([1, 2])
    with col_demo:
        if st.button("▶ Load 50-Transaction Demo", type="secondary", use_container_width=True):
            _load_vouching_demo()
            st.success("Demo loaded! Scroll down to see results.")
    with col_info:
        st.info("Demo includes 42 clean + 8 mismatched transactions covering all 8 discrepancy types.")

    st.markdown("#### Or upload your own files")
    vouch_cols    = st.columns(3)
    vouch_uploads: dict[str, object] = {}
    for idx, sheet in enumerate(VOUCH_FILES):
        col = vouch_cols[idx % 3]
        f   = col.file_uploader(f"{sheet}.csv / .xlsx", type=["csv", "xlsx"], key=f"vouch_{sheet}")
        if f:
            vouch_uploads[sheet] = f

    if len(vouch_uploads) == 6:
        if st.button("🔍 Run Vouching Analysis", type="primary", use_container_width=True):
            _run_vouching_from_uploads(vouch_uploads)

    if "vouch_results" in st.session_state:
        _render_vouching_results()
