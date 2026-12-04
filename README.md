# AuditPilot — Offline AI Co-Pilot for Indian CA Firms

AuditPilot automates document verification for Chartered Accountancy firms in India. It
reads a mixed batch of client financial documents (PDF, Excel, CSV, TXT), classifies
them, extracts structured fields, cross-verifies the numbers using Indian GST/TDS rules,
and produces a severity-ranked Excel audit report.

It runs **entirely on the firm's own machine**. Client data (PAN, GSTIN, bank statements,
tax returns) never leaves the office: the only network call is to a local Ollama server
at `localhost:11434`. There are no API keys, no telemetry and no cloud dependencies.

## Why

A CA intern spends 6–8 hours a day matching invoices against GST returns, checking TDS,
and reconciling bank statements by hand. The work is mechanical and error-prone, and the
data is too sensitive to send to cloud AI services. AuditPilot brings the model to the data.

## Design: rules decide, the LLM only assists

- **22 deterministic checks** produce every finding: 9 cross-document checks and 13
  vouching-chain checks. Each finding has a `rule_ref` pointing to the rule that proved it.
- **The local LLM is a fallback.** It classifies documents the keyword rules can't place
  and extracts fields from messy layouts. Its output is validated against a schema in
  code, and anything invalid becomes `null`; values are never guessed. The model never
  produces a finding.
- **`Decimal` for all money math**, never `float`.
- **Tax rates and tolerances live in [`config/tax_rules.yaml`](config/tax_rules.yaml)**, so
  rates can be corrected without changing code.
- **Works without Ollama.** Rule-based classification and all 22 checks still run.

```
Documents ─▶ Ingestion ─▶ Classifier (keyword rules → local LLM fallback)
          ─▶ Field extractor (schema-validated)
          ─▶ Verification engine (9 checks) + Sales vouching engine (13 checks)
          ─▶ Excel report (severity-ranked)
```

## Features

| Module | What it does |
|---|---|
| General audit | Invoice math, GST slab validity, CGST/SGST split, invoices vs GSTR-1, ITC vs GSTR-3B, TDS deducted vs deposited, bank balance roll-forward |
| Sales vouching | Traces each transaction PO → SO → Delivery Challan → Invoice → Sales Register → GSTR-1 and reports the exact break point: missing links, amount/quantity excess, GST mismatches, invoices missing from GSTR-1, GSTIN mismatches, duplicate invoice numbers, filing-period mismatches |
| Resilient loading | Recovers Tally/bank-portal CSV exports that have title rows above the header |
| Reporting | Multi-sheet Excel reports with severity colour-coding |

## Quick start

```bash
pip install -r requirements.txt

# Optional: local LLM fallback (https://ollama.com)
ollama pull llama3.1:8b          # or deepseek-r1:1.5b on low-RAM machines

streamlit run app.py             # or double-click run.bat on Windows
```

To try it without any files, click **Load Demo Data** in the sidebar, or open the
**Sales Vouching** tab and click **Load 50-Transaction Demo**. Both use synthetic data.

The model is chosen in this order: `$OLLAMA_MODEL`, then `llama3.1:8b`, then `mistral:7b`,
then `deepseek-r1:1.5b`.

## Tests

```bash
pytest -q        # 32 passed
```

The core regression test uses a synthetic 50-transaction dataset with **8 planted errors**.
The requirement is that every planted error is caught with the correct check ID, with no
false positives on the clean transactions.

The run flags **9** transactions: the 8 planted errors plus `TXN041`, because `TXN042`
reuses its invoice number. Both sides of a duplicate invoice need investigating, so this
is the correct audit behaviour, and the test asserts it explicitly.

## Project layout

```
app.py                      Streamlit UI (Upload · Results · Report · Sales Vouching)
config/tax_rules.yaml       GST slabs, TDS sections, tolerances
src/llm/local.py            Single localhost-only Ollama client
src/ingestion/              Text extraction, classifier, schema-validated extractor
src/verification/engine.py  9 cross-document checks
src/vouching/               6-document chain matcher + resilient table loader
src/reporting/generator.py  Excel report builders
tests/                      32 pytest tests
sample_data/                Synthetic demo documents and vouching dataset
docs/                       Project pitch deck
```

## Limitations and roadmap

- Only digital PDFs are supported. Scanned documents and Hindi OCR (Tesseract/EasyOCR) are planned.
- No persistence yet. A multi-client SQLite store is planned.
- Planned: Tally Prime import, purchase vouching, payroll checks, PDF reports, and a Windows installer.
- Tax rates in `tax_rules.yaml` must be verified against official CBIC sources before production use.

See [PROJECT_REPORT_AuditPilot.md](PROJECT_REPORT_AuditPilot.md) for the full technical
write-up.

All demo data in this repository is synthetic. No client data is included.
