# AuditPilot — 3-Minute Demo Script

> Rehearse ×3, cold-start each time. If a step exceeds its time box twice,
> cut scope — don't talk faster.

## Pre-demo checklist (every single time)
- [ ] Wi-Fi **OFF** (do it on camera — it's the differentiator)
- [ ] Cold start: double-click `run.bat`
- [ ] `sample_data/vouching/` CSVs present (else `python sample_data/vouching/generate_data.py`)
- [ ] Backup video on laptop AND phone
- [ ] Pre-generated Excel report on Desktop (in case live export fails)

## The script

**0:00–0:20 — The hook.**
Turn Wi-Fi off on camera.
> "400,000 CA firms. 6–8 intern-hours a day on manual verification. And this
> data legally can't touch cloud AI. So we brought the AI to the data."

**0:20–0:50 — Upload.**
Open Sales Vouching tab → Load Demo Dataset (or drag the 6 CSVs in).
Point at the sidebar: *"Ollama running locally — zero cloud, no API keys."*

**0:50–1:50 — The catch.**
Results: 50 transactions, planted errors caught. Open one HIGH:
> "TXN013 — Sales Register booked GST at 12%, invoice charged 18%.
> Deterministic rule, not model guesswork. Every finding cites the rule
> that proved it."
Scroll the list: duplicates, missing GSTR-1 entries, GSTIN mismatches, timing.

**1:50–2:20 — The report.**
One click → Excel. Open it.
> "This is what the intern hands the CA for sign-off. 4 sheets, severity-ranked."

**2:20–3:00 — The close.**
> "6–8 hours → 3 minutes, on an ordinary laptop, zero cloud. Proven by our
> test suite: 8 out of 8 seeded errors caught, zero false alarms on the clean
> set. The same offline runtime is the pattern for legal, healthcare — every
> privacy-locked profession. That's what next India runs on."

## 90-second backup video script

This is the shorter recorded fallback (DoD requirement) — no live audience
pacing, just proof the thing works. Record with Win+G (Xbox Game Bar) →
Win+Alt+R to start/stop, capturing the browser window at localhost:8501.

**0:00–0:10 — Hook.** Wi-Fi off on camera.
> "400,000 CA firms lose 6–8 intern-hours a day verifying documents by hand —
> and that data can't legally touch cloud AI. So we brought the AI to the data."

**0:10–0:25 — Upload.** Sales Vouching tab → Load Demo Dataset.
> "Ollama running locally in the sidebar — zero cloud, no API keys."

**0:25–1:00 — The catch.** Open TXN013 (HIGH).
> "Sales Register booked GST at 12%, invoice charged 18%. Caught by a
> deterministic rule, not a model guess — every finding cites the rule that proved it."

**1:00–1:20 — The report.** One click → Excel, open it.
> "This is what the intern hands the CA for sign-off."

**1:20–1:30 — Close.**
> "6–8 hours to 3 minutes. Zero cloud. Proven: 8 of 8 seeded errors caught,
> zero false alarms on the clean set."

## If a judge asks…
- **"What if there are no errors?"** → run the clean general-audit demo: zero findings, and the test suite proves zero false HIGHs.
- **"How do you know it's right?"** → every `Discrepancy` carries a `rule_ref`; open `config/tax_rules.yaml`.
- **"What about scanned documents?"** → roadmap: Tesseract + EasyOCR with Hindi packs; scan detection already degrades gracefully.
- **"Does the LLM decide?"** → No. Rules decide, LLM only classifies/extracts, and its output is validated in code (`tests/test_extractor_validation.py`).
