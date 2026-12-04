# AuditPilot — Complete Project Report

> **Purpose of this document:** a full technical and product record of the AuditPilot
> project — architecture, implementation, engineering decisions, results, and roadmap.
> Written to be self-contained: a reviewer or hiring manager reading only this file
> should understand exactly what was built, how, and why.

| | |
|---|---|
| **Project** | AuditPilot — Offline AI Co-Pilot for Indian CA Firms |
| **Repository** | https://github.com/SANGRAMLEMBE/AuditPilot |
| **Author** | Sangram Lembe · sangramlembe9696@gmail.com |
| **Context** | India Runs Hackathon (Redrob AI × Hack2Skill) — Track 1: AI Systems & Workflow Innovation |
| **Status** | Working MVP — 32 automated tests passing, demo-ready |
| **Language** | Python 3.12 |
| **Codebase size** | ~3,430 lines of Python (≈2,000 application + ~380 tests + ~800 tooling) |
| **License / data** | No client data in repo; all demo data synthetic |

---

## 1 · Executive Summary

AuditPilot is a **fully offline document verification system** for Chartered Accountancy
firms in India. It ingests a mixed batch of client financial documents (PDF, Excel, CSV,
TXT), classifies each one, extracts structured fields, cross-verifies the numbers across
documents using deterministic Indian tax logic, and produces a severity-ranked Excel audit
report.

**The core engineering thesis:** rules decide, the LLM only assists. Every discrepancy in
the output is produced by deterministic tax logic and carries a `rule_ref` pointing at the
config file that proved it. The local language model is used *only* for classifying unusual
documents and extracting fields from messy layouts — its output is validated against a
schema in code and discarded if invalid. The model never produces a finding.

**Why offline is the product, not a feature:** CA firms handle PAN numbers, GSTINs, bank
statements and tax returns. This data legally and ethically cannot be sent to cloud AI
services. AuditPilot's only network call is to `http://localhost:11434` (Ollama). There are
no API keys, no telemetry, and no cloud dependency of any kind — the application runs with
Wi-Fi physically disabled.

---

## 2 · Problem & Use Case

### 2.1 The manual workflow being replaced

Every month, a CA firm's client sends a bulk dump of documents. A junior intern must then,
by hand:

1. Read every sales and purchase invoice
2. Total all invoice values and tax amounts
3. Compare those totals against what was reported in the GSTR-1 return
4. Verify TDS deducted equals TDS deposited to government
5. Reconcile the bank statement against the books
6. For trading businesses: trace each transaction across six documents —
   Purchase Order → Sales Order → Delivery Challan → Invoice → Sales Register → GSTR-1

This consumes **6–8 hours per intern per day**. It is mechanical, error-prone, and
displaces the audit judgement work an articleship is supposed to teach.

### 2.2 Why existing tools don't solve it

| Tool | Why it fails here |
|---|---|
| Cloud AI chatbots / LLM APIs | Client financial data cannot be sent off-premises — a hard legal and professional constraint, not a preference |
| Tally Prime | An accounting system of record. It stores transactions; it does not cross-verify them against statutory returns |
| Generic OCR / IDP tools | Extract text but embed no Indian GST/TDS logic, so the reconciliation work remains manual |

### 2.3 Target user

A CA firm's articled intern, operating on an ordinary Windows laptop (8 GB RAM, no GPU),
inside the firm's own premises. Output must land in Excel, because that is where CA firms
already work.

---

## 3 · System Architecture

### 3.1 High-level pipeline

```
                    ┌──────────────────────────────────────────┐
                    │  CA FIRM'S LOCAL MACHINE — 100% OFFLINE  │
                    └──────────────────────────────────────────┘

  Documents in                    ┌─────────────────────┐
  PDF · XLSX · CSV · TXT  ──────▶ │  INGESTION (ocr.py) │
                                  │  pdfplumber/pandas  │
                                  └──────────┬──────────┘
                                             ▼
                                  ┌─────────────────────┐
                                  │  CLASSIFIER         │
                                  │  keyword rules      │──── confident? ──┐
                                  │  (instant, ~70%)    │                  │
                                  └──────────┬──────────┘                  │
                                    no (~30%)│                             │
                                             ▼                             │
                                  ┌─────────────────────┐                  │
                                  │  LOCAL LLM (Ollama) │                  │
                                  │  localhost:11434    │                  │
                                  │  output validated   │                  │
                                  │  against enum       │                  │
                                  └──────────┬──────────┘                  │
                                             ▼                             ▼
                                  ┌──────────────────────────────────────────┐
                                  │  FIELD EXTRACTOR                         │
                                  │  per-doctype JSON schema · validated     │
                                  │  in code · invalid → null, never guessed │
                                  └──────────┬───────────────────────────────┘
                                             ▼
              ┌──────────────────────────────┴───────────────────────────┐
              ▼                                                          ▼
  ┌───────────────────────────┐                      ┌──────────────────────────────┐
  │  VERIFICATION ENGINE      │                      │  SALES VOUCHING ENGINE       │
  │  9 deterministic checks   │                      │  13 chain checks             │
  │  Decimal math · no floats │                      │  PO→SO→DC→INV→SR→GSTR-1      │
  │  rules from YAML config   │                      │  rules from YAML config      │
  └───────────┬───────────────┘                      └──────────────┬───────────────┘
              └──────────────────────────┬───────────────────────────┘
                                         ▼
                              ┌──────────────────────┐
                              │  REPORT GENERATOR    │
                              │  xlsxwriter          │
                              │  severity-ranked     │
                              └──────────┬───────────┘
                                         ▼
                              Excel audit report (.xlsx)
```

### 3.2 Architectural decisions and their rationale

| Decision | Rationale |
|---|---|
| **Rules-first, LLM-fallback hybrid** | Keyword classification handles the majority of documents instantly and deterministically. The LLM is invoked only when rules are not confident, which keeps the system fast on low-spec hardware and keeps outputs auditable |
| **LLM never produces findings** | A CA must be able to defend every finding to a tax authority. Model output is inherently non-deterministic, so it is confined to classification and extraction, both validated in code |
| **`Decimal` for all money math, never `float`** | Floating-point drift is unacceptable in financial reconciliation. Both engines parse to `Decimal` at the boundary |
| **Tax rates in `config/tax_rules.yaml`, never in code** | Indian GST slabs and TDS rates change by statute. Config-driven rules mean a CA can correct them without a code change or redeploy |
| **Every finding carries a `rule_ref`** | Answers the auditor's question "how do you know this is right?" by pointing at the exact rule that proved it |
| **Single LLM access point (`src/llm/local.py`)** | The offline guarantee is enforced structurally — one module, hardcoded `localhost`, easy to audit |
| **Graceful degradation when Ollama is absent** | Rule-based classification and all deterministic checks continue working with no model at all. The AI is an enhancement, not a dependency |

---

## 4 · Repository Structure

```
AuditPilot/
├── app.py                          # Streamlit UI — 4 tabs (645 LOC)
│                                   #   all functions defined before UI code
│                                   #   (Streamlit executes top-to-bottom)
├── requirements.txt                # 9 deps, zero cloud SDKs
├── run.bat                         # double-click launcher for CA firms
├── DEMO.md                         # 3-minute + 90-second demo scripts
├── PROJECT_REPORT_AuditPilot.md    # this document
│
├── config/
│   └── tax_rules.yaml              # GST slabs, TDS sections, tolerances
│
├── src/
│   ├── config.py                   # YAML loader + safe defaults (61 LOC)
│   ├── llm/
│   │   └── local.py                # Ollama HTTP client, localhost-only (117 LOC)
│   ├── ingestion/
│   │   ├── ocr.py                  # PDF/Excel/CSV/TXT text extraction (55 LOC)
│   │   ├── classifier.py           # keyword rules + LLM fallback (105 LOC)
│   │   └── extractor.py            # schema-driven field extraction (214 LOC)
│   ├── verification/
│   │   └── engine.py               # 9 cross-document checks (261 LOC)
│   ├── vouching/
│   │   ├── matcher.py              # 6-document chain matching (234 LOC)
│   │   └── loader.py               # resilient CSV/Excel table loader (101 LOC)
│   └── reporting/
│       └── generator.py            # xlsxwriter Excel reports (290 LOC)
│
├── tests/                          # 32 tests, all passing
│   ├── test_engine.py              # 10 tests — verification checks
│   ├── test_vouching.py            # 5 tests — the golden-rule seeded dataset
│   ├── test_extractor_validation.py# 9 tests — LLM output validation
│   ├── test_vouching_loader.py     # 5 tests — messy CSV recovery
│   └── test_classifier_rules.py    # 3 tests — keyword classification
│
└── sample_data/
    ├── (7 general-audit demo files)
    └── vouching/
        ├── generate_data.py        # generates 50-transaction dataset
        └── (6 CSVs — 42 clean + 8 planted errors)
```

---

## 5 · Implementation Detail

### 5.1 Ingestion (`src/ingestion/ocr.py`)

Routes by file extension: `pdfplumber` for PDFs (extracting both text and table
structures), `pandas` for Excel/CSV, direct decode for TXT. Extraction failures return a
diagnostic string rather than raising, so one malformed file cannot abort a batch.

### 5.2 Classification (`src/ingestion/classifier.py`)

A weighted keyword-scoring classifier over 11 document types (`SALES_INVOICE`,
`PURCHASE_INVOICE`, `GSTR_1`, `GSTR_3B`, `BANK_STATEMENT`, `TDS_CERTIFICATE`,
`PAYMENT_VOUCHER`, `EXPENSE_RECEIPT`, `BALANCE_SHEET`, `PNL_STATEMENT`, `UNKNOWN`).

Keywords carry `strong` (weight 2) or `medium` (weight 1) confidence, and match against
both document text and filename. Score thresholds map to confidence: `≥4 → 0.95`,
`≥2 → 0.85`, otherwise `0.70`. Only when *no* rule matches does the LLM get invoked, and
its response is validated against the type enum — anything unrecognised becomes `UNKNOWN`
rather than a guess.

### 5.3 Local LLM client (`src/llm/local.py`)

The single point of model access. Talks to Ollama's HTTP API at a hardcoded
`http://localhost:11434`. Features:

- **Model preference chain:** `$OLLAMA_MODEL` env var → `llama3.1:8b` → `mistral:7b` →
  `deepseek-r1:1.5b` → first available. The system automatically upgrades if a better
  model is pulled, with no code change.
- **`<think>` block stripping** — `deepseek-r1` emits chain-of-thought reasoning blocks
  that must be removed before JSON parsing.
- **Temperature 0** for reproducibility.
- **Never raises.** Any failure returns an empty string, which callers must treat as
  "model unavailable" — never as licence to fabricate.

### 5.4 Field extraction (`src/ingestion/extractor.py`)

Per-document-type JSON schemas define exactly which fields to extract. The prompt instructs
the model to copy values exactly and use `null`/`0` for anything absent — explicitly
forbidding calculation or inference.

Post-processing is where the reliability actually comes from:

- `parse_model_json()` strips markdown fences and tolerates surrounding prose by taking the
  outermost `{...}` span
- `validate_fields()` coerces every value against the schema type; unparseable values become
  `null` or `0`, never a fabricated number
- One bounded retry with a stricter instruction handles the "valid JSON wrapped in stray
  prose" failure mode
- `_relevant_excerpt()` sends the document's **head *and* tail** rather than a blind head
  cutoff — summary values such as closing balance and totals commonly appear at the *end*
  of bank statements and registers

### 5.5 Verification engine (`src/verification/engine.py`) — 9 checks

Groups documents by type, then dispatches deterministic checks. All arithmetic in `Decimal`;
all thresholds from `config/tax_rules.yaml`.

| # | Check ID | Logic |
|---|---|---|
| 1 | `INVOICE_MATH_ERROR` | taxable + taxes must equal printed total (±₹2 tolerance for per-line rounding) |
| 2 | `GST_RATE_INVALID` | effective tax rate must match a configured GST slab (±0.3pp) |
| 3 | `CGST_SGST_SPLIT_UNEQUAL` | intra-state supply requires CGST and SGST split equally |
| 4 | `TAX_TYPE_MIXED` | an invoice cannot carry both IGST and CGST/SGST |
| 5 | `GST_SALES_MISMATCH` | sum of invoice taxable values must equal GSTR-1 reported outward supplies |
| 6 | `GST_TAX_MISMATCH` | sum of invoice tax must equal GSTR-1 reported tax |
| 7 | `ITC_CLAIM_MISMATCH` | ITC claimed in GSTR-3B must match eligible input tax from purchase invoices |
| 8 | `TDS_DEPOSIT_MISMATCH` | TDS deducted must equal TDS deposited to government |
| 9 | `BANK_BALANCE_MISMATCH` | opening balance + credits − debits must equal closing balance |

Each produces a `Discrepancy` dataclass carrying severity (HIGH/MEDIUM/LOW), category,
human-readable description, expected vs found values, the documents involved, and a
`rule_ref`.

### 5.6 Sales vouching engine (`src/vouching/matcher.py`) — 13 checks

Walks the full six-document chain per transaction and reports at the exact break point.

| Check ID | Detects |
|---|---|
| `MISSING_SO` / `MISSING_DC` / `MISSING_INVOICE` / `MISSING_SR_ENTRY` | a break in the document chain |
| `PO_SO_AMT_MISMATCH` | Sales Order value exceeds Purchase Order sanctioned amount |
| `DC_QTY_EXCESS` | Delivery Challan quantity exceeds Sales Order quantity |
| `SR_TAXABLE_MISMATCH` | Sales Register taxable value ≠ invoice taxable value |
| `GST_SR_MISMATCH` | invoice GST ≠ Sales Register GST |
| `GST_GSTR1_MISMATCH` | invoice GST ≠ GSTR-1 reported GST |
| `INVOICE_MISSING_GSTR1` | invoice raised but never reported in the GST return |
| `GSTIN_MISMATCH` | customer GSTIN differs between invoice and GSTR-1 |
| `DUPLICATE_INVOICE_NO` | same invoice number used more than once |
| `TIMING_MISMATCH` | invoice month ≠ GSTR-1 filing period |

### 5.7 Resilient table loading (`src/vouching/loader.py`)

Real-world CSV exports from Tally and bank portals frequently carry title/metadata rows
above the actual header, which breaks naive `pd.read_csv`. The loader implements a recovery
cascade:

1. Fast path — clean single-table parse
2. **Header recovery** — scans *backward* from the last non-blank line to find where the
   consistent-width data block begins. (An earlier implementation used the most-common
   column count, which misfired whenever there were more title rows than data rows — a real
   bug found and fixed during testing with actual company data.)
3. Tolerant python-engine parse with bad-line skipping
4. Column validation — reports precisely which required columns are missing rather than
   failing opaquely

### 5.8 Reporting (`src/reporting/generator.py`)

Two `xlsxwriter` report builders:

- **General audit report** — 4 sheets: `Summary`, `Documents`, `Discrepancies`, `Invoices`
- **Vouching report** — 3 sheets: `Summary`, `All Transactions`, `Exceptions`

Severity colour-coding, frozen header rows, and auto-fitted column widths.

### 5.9 User interface (`app.py`)

Streamlit application with four tabs: Upload & Process, Results, Download Report, Sales
Vouching. Sidebar shows live Ollama connection status (green/red) — there is no API key
field anywhere in the UI, by design.

The upload tab includes an in-app guidance panel listing supported document types with
example filenames, and explicit warnings about what *not* to upload (Tally's internal
`.1800`/`.TSF` database files, unsupported `.docx`).

---

## 6 · Engineering Practices

### 6.1 Testing strategy

**32 automated tests, all passing.** The centrepiece is a *golden-rule* test built on a
synthetic 50-transaction dataset containing exactly 8 deliberately planted errors:

```
Requirement: 8/8 planted errors caught, with the correct check ID,
             and ZERO false positives on the 42 clean transactions.
```

Verified result: 9 transactions fail — the 8 planted errors plus `TXN041`, which correctly
fails because `TXN042` duplicates its invoice number. Both sides of a duplicate must be
investigated, so this is correct audit behaviour, and the test asserts it explicitly.

Coverage by area:

| Test file | Tests | Covers |
|---|---|---|
| `test_engine.py` | 10 | each verification check, plus "clean set produces zero findings" and "every finding carries a rule_ref" |
| `test_vouching.py` | 5 | the seeded golden-rule dataset, duplicate-pair handling, severity assignment |
| `test_extractor_validation.py` | 9 | JSON parsing, fence stripping, `<think>` removal, type coercion, excerpt logic |
| `test_vouching_loader.py` | 5 | messy CSV recovery including the real title-row failure |
| `test_classifier_rules.py` | 3 | keyword classification confidence |

### 6.2 Verified offline guarantee

A repository-wide audit confirms the only outbound network call is to `localhost:11434`.
The cloud LLM SDK was removed from `requirements.txt` entirely. The application has been
run end-to-end with Wi-Fi disabled.

### 6.3 Performance

Measured on an ordinary Windows laptop, no GPU:

- **50-transaction vouching chain: 0.19 seconds** (all 13 checks, all transactions)
- Rule-based classification: instant, no model invocation
- LLM fallback: 30–60s per document on `deepseek-r1:1.5b` (only for documents rules can't classify)

---

## 7 · Chronological Record — What Was Built

| Phase | Work completed |
|---|---|
| **1 · MVP foundation** | Streamlit 4-tab application; PDF/Excel/CSV/TXT ingestion; rule-based classifier; field extraction; 3 initial verification checks; Excel report generator; 7 synthetic demo documents |
| **2 · Sales vouching module** | Built after direct feedback from a practising CA. Six-document chain matcher; 50-transaction synthetic dataset generator with 8 planted errors; 13 chain checks; dedicated 3-sheet vouching report |
| **3 · Bug fixes** | Resolved `NameError` from Streamlit's top-to-bottom execution by restructuring `app.py` so every function is defined before any UI code; fixed Windows console Unicode failures on the rupee symbol |
| **4 · Offline conversion** | Removed the cloud LLM API dependency entirely. Built `src/llm/local.py` as a single localhost-only Ollama client with automatic model preference chain and `<think>` stripping. Removed the API key field from the UI, replaced with a live Ollama status indicator |
| **5 · Production hardening** | Extracted all tax rates and tolerances to `config/tax_rules.yaml` with a loader providing safe defaults; converted all money math to `Decimal`; added `rule_ref` provenance to every finding; expanded verification from 3 to 9 checks |
| **6 · Test suite** | Built 32 tests including the golden-rule seeded dataset assertion (8/8 caught, 0 false positives) |
| **7 · Real-data resilience** | Tested against a real company's document folder. Found and fixed: a CSV parser failure on title-row exports; a UI bug rendering extraction errors as a fake field named "Error"; missing classification rules for Balance Sheet and P&L documents |
| **8 · Deployment & demo** | `run.bat` double-click launcher with Ollama detection; `DEMO.md` with timed 3-minute and 90-second scripts; pre-generated backup Excel report |
| **9 · Documentation** | Architecture and context documentation; 14-slide submitted pitch deck; this report |

---

## 8 · Known Limitations (Honest Assessment)

These are real and deliberately documented rather than hidden:

1. **Small-model extraction ceiling.** `deepseek-r1:1.5b` returns sparse or empty
   extraction on long, noisy real-world documents (e.g. a 12-month bank statement). This is
   a model-capacity limit, not a code defect — the architecture already auto-upgrades to
   `llama3.1:8b` when pulled. *Tested finding:* Ollama's `format:"json"` grammar mode made
   this specific model **worse**, regressing even simple cases to empty output, so it is
   deliberately not used.
2. **No OCR for scanned documents.** Only digital/text PDFs are supported. Scanned pages and
   camera photos require Tesseract/EasyOCR integration (planned).
3. **No Hindi language support** yet — relevant for many Indian source documents.
4. **Balance Sheet / P&L / Payment Vouchers classify correctly but have no verification
   logic** — they appear in the document register but do not yet feed any check.
5. **No persistence.** Everything is in-memory per session; no multi-client database or
   historical comparison.
6. **`.docx` unsupported** — Word documents must be exported to PDF first.
7. **Tax rates require professional verification.** The values in `tax_rules.yaml` are
   marked for confirmation against CBIC sources before any production deployment. This is
   precisely why they live in config rather than code.

---

## 9 · Future Scope

| Priority | Capability | Detail |
|---|---|---|
| **1** | Scanned & Hindi document support | Tesseract with `eng+hin` language packs, EasyOCR for mixed-script documents, OpenCV preprocessing (deskew, contrast, denoise) |
| **2** | Multi-client persistence | SQLite store for clients, documents, and historical findings; month-over-month comparison; search and filter |
| **3** | Tally Prime integration | Import Tally ledger/GST/voucher exports directly; map Tally column names to internal field names |
| **4** | Additional audit modules | Purchase vouching (mirror of sales); payroll verification (salary slip ↔ bank payment ↔ TDS); fixed-asset depreciation schedules; cash book reconciliation |
| **5** | Desktop packaging | PyInstaller `.exe` installer so CA firms never touch a terminal |
| **6** | Reporting enhancements | PDF output alongside Excel; firm letterhead; timestamped audit trail; AI-drafted audit observations (strictly grounded in verified findings, never speculative) |
| **7** | Balance Sheet / P&L verification | Ratio checks, prior-period comparison, and tie-out against the trial balance |

---

## 10 · Technology & Skills Matrix

*This section maps the work to skills, for résumé and role-matching purposes.*

### 10.1 Technologies used

| Category | Technology |
|---|---|
| Language | Python 3.12 (type hints, dataclasses, `from __future__ import annotations`) |
| Web UI | Streamlit |
| AI / LLM | Ollama (local inference server), Llama 3.1 8B, Mistral 7B, DeepSeek-R1 1.5B; prompt engineering; schema-validated structured output |
| Document processing | pdfplumber (text + table extraction), pandas, openpyxl |
| Data & precision | `decimal.Decimal` financial arithmetic, pandas DataFrames |
| Report generation | xlsxwriter (multi-sheet, conditional formatting, frozen panes) |
| Configuration | PyYAML, environment variables, layered defaults |
| Testing | pytest — unit, integration, and golden-dataset regression tests |
| Tooling | Git, python-pptx (automated deck generation), Windows batch scripting |
| Platform | Windows 11; designed for 8 GB RAM, no-GPU hardware |

### 10.2 Engineering competencies demonstrated

- **AI systems architecture** — designing a hybrid deterministic/probabilistic pipeline with
  explicit confidence gating, where the non-deterministic component is deliberately confined
  and its output validated
- **LLM integration & reliability engineering** — structured output extraction from small
  local models, schema validation, bounded retries, graceful degradation, and empirical
  evaluation of model behaviour (including documenting a change that measurably *hurt*
  performance and reverting it)
- **Privacy-first / on-premise system design** — architecting for a hard constraint that no
  data may leave the machine, and making that guarantee structurally verifiable
- **Financial software engineering** — `Decimal` precision, tolerance handling, auditability
  and provenance (`rule_ref`) as first-class requirements
- **Domain modelling** — encoding Indian GST and TDS statutory rules, GSTIN structure, and
  multi-document audit trails
- **Test engineering** — designing a seeded-error dataset as an executable correctness
  specification ("8/8 caught, 0 false positives")
- **Defensive data engineering** — resilient parsing of malformed real-world CSV/Excel exports
- **Product engineering** — building to an actual practitioner's workflow, incorporating
  domain-expert feedback, and shipping in the format the user already lives in (Excel)
- **Technical communication** — architecture documentation, demo scripting, pitch deck authoring

### 10.3 Quantified outcomes

- Reduces a **6–8 hour** manual verification task to **2–3 minutes**
- **22 deterministic checks** implemented (9 cross-document + 13 vouching chain)
- **50-transaction chain verified in 0.19 seconds** on commodity hardware
- **32 automated tests**, 100% passing, including an 8/8 seeded-error regression guarantee
- **Zero** cloud dependencies, API keys, or outbound network calls
- Runs on hardware as modest as an **8 GB RAM laptop with no GPU**

---

## 11 · How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) install Ollama for AI fallback — from ollama.com
ollama pull llama3.1:8b        # or deepseek-r1:1.5b on low-RAM machines

# 3. Generate the synthetic vouching dataset (first run only)
python sample_data/vouching/generate_data.py

# 4. Launch
streamlit run app.py           # or double-click run.bat on Windows

# Run the test suite
pytest -q                      # expect 32 passed
```

The application works with Ollama absent — rule-based classification and all 22
deterministic checks continue to function.

---

*Document generated as a project record. All figures verified against the codebase and
test suite at time of writing.*
