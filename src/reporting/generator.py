import io
from datetime import datetime

import pandas as pd

from src.verification.engine import Discrepancy


def generate_excel_report(documents: list[dict], discrepancies: list[Discrepancy]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        wb = writer.book

        # ── formats ────────────────────────────────────────────────────────
        hdr   = wb.add_format({"bold": True, "bg_color": "#1a1a2e", "font_color": "#ffffff", "border": 1, "align": "center"})
        title = wb.add_format({"bold": True, "font_size": 16, "font_color": "#1a1a2e"})
        sub   = wb.add_format({"bold": True, "font_size": 11})
        norm  = wb.add_format({"font_size": 10})
        red   = wb.add_format({"bg_color": "#ffe0e0", "border": 1})
        yel   = wb.add_format({"bg_color": "#fff9cc", "border": 1})
        grn   = wb.add_format({"bg_color": "#e0ffe0", "border": 1})
        money = wb.add_format({"num_format": "₹#,##0.00", "border": 1})

        _write_summary(writer, wb, title, sub, norm, documents, discrepancies)
        _write_documents(writer, wb, hdr, norm, documents)
        _write_discrepancies(writer, wb, hdr, red, yel, grn, discrepancies)
        _write_invoices(writer, wb, hdr, norm, money, documents)

    return buf.getvalue()


# ── sheet writers ──────────────────────────────────────────────────────────

def _write_summary(writer, wb, title_fmt, sub_fmt, norm_fmt, documents, discrepancies):
    ws = wb.add_worksheet("Summary")
    writer.sheets["Summary"] = ws
    ws.set_column("A:A", 38)
    ws.set_column("B:B", 22)

    ws.write("A1", "AuditPilot — Audit Summary Report", title_fmt)
    ws.write("A2", f"Generated: {datetime.now().strftime('%d %b %Y  %H:%M')}", norm_fmt)
    ws.write("A3", f"Total documents processed: {len(documents)}", norm_fmt)

    row = 5
    ws.write(row, 0, "DOCUMENTS BY TYPE", sub_fmt)
    row += 1
    counts: dict[str, int] = {}
    for d in documents:
        counts[d["type"]] = counts.get(d["type"], 0) + 1
    for k, v in sorted(counts.items()):
        ws.write(row, 0, k.replace("_", " "), norm_fmt)
        ws.write(row, 1, v, norm_fmt)
        row += 1

    row += 1
    ws.write(row, 0, "DISCREPANCY SUMMARY", sub_fmt)
    row += 1
    sev_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for d in discrepancies:
        sev_counts[d.severity] = sev_counts.get(d.severity, 0) + 1
    ws.write(row, 0, "Total discrepancies", norm_fmt); ws.write(row, 1, len(discrepancies), norm_fmt); row += 1
    ws.write(row, 0, "HIGH severity", norm_fmt);       ws.write(row, 1, sev_counts["HIGH"], norm_fmt);   row += 1
    ws.write(row, 0, "MEDIUM severity", norm_fmt);     ws.write(row, 1, sev_counts["MEDIUM"], norm_fmt); row += 1
    ws.write(row, 0, "LOW severity", norm_fmt);        ws.write(row, 1, sev_counts["LOW"], norm_fmt)


def _write_documents(writer, wb, hdr_fmt, norm_fmt, documents):
    rows = []
    for d in documents:
        f = d.get("fields", {})
        rows.append({
            "Filename":        d["filename"],
            "Document Type":   d["type"].replace("_", " "),
            "Confidence":      f"{d.get('confidence', 0):.0%}",
            "Status":          d.get("status", "Processed"),
            "Key Detail":      _key_detail(d),
        })
    df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=["Filename", "Document Type", "Confidence", "Status", "Key Detail"])
    df.to_excel(writer, sheet_name="Documents", index=False)
    ws = writer.sheets["Documents"]
    for col_num, _ in enumerate(df.columns):
        ws.write(0, col_num, df.columns[col_num], hdr_fmt)
    ws.set_column("A:A", 35)
    ws.set_column("B:B", 22)
    ws.set_column("C:C", 12)
    ws.set_column("D:D", 12)
    ws.set_column("E:E", 45)


def _write_discrepancies(writer, wb, hdr_fmt, red_fmt, yel_fmt, grn_fmt, discrepancies):
    if not discrepancies:
        df = pd.DataFrame([{"Status": "No discrepancies found — All checks passed!"}])
        df.to_excel(writer, sheet_name="Discrepancies", index=False)
        return

    rows = []
    for d in discrepancies:
        rows.append({
            "Severity":         d.severity,
            "Category":         d.category.replace("_", " "),
            "Description":      d.description,
            "Expected":         d.expected,
            "Found":            d.found,
            "Files Involved":   ", ".join(d.documents_involved),
        })
    df = pd.DataFrame(rows)
    df.to_excel(writer, sheet_name="Discrepancies", index=False)
    ws = writer.sheets["Discrepancies"]
    cols = list(df.columns)
    for col_num, col_name in enumerate(cols):
        ws.write(0, col_num, col_name, hdr_fmt)

    severity_fmt = {"HIGH": red_fmt, "MEDIUM": yel_fmt, "LOW": grn_fmt}
    for row_idx, row in df.iterrows():
        fmt = severity_fmt.get(row["Severity"], grn_fmt)
        for col_idx, val in enumerate(row):
            ws.write(row_idx + 1, col_idx, val, fmt)

    ws.set_column("A:A", 10)
    ws.set_column("B:B", 25)
    ws.set_column("C:C", 55)
    ws.set_column("D:D", 30)
    ws.set_column("E:E", 30)
    ws.set_column("F:F", 40)


def _write_invoices(writer, wb, hdr_fmt, norm_fmt, money_fmt, documents):
    invoices = [d for d in documents if d["type"] in ("SALES_INVOICE", "PURCHASE_INVOICE")]
    if not invoices:
        return

    rows = []
    for inv in invoices:
        f = inv.get("fields", {})
        rows.append({
            "File":            inv["filename"],
            "Type":            inv["type"].replace("_", " "),
            "Invoice No":      f.get("invoice_number") or f.get("invoice_no", ""),
            "Date":            f.get("invoice_date", ""),
            "Party Name":      f.get("seller_name") or f.get("vendor_name", ""),
            "GSTIN":           f.get("seller_gstin") or f.get("vendor_gstin", ""),
            "Taxable Amt":     _safe_num(f.get("taxable_amount")),
            "CGST":            _safe_num(f.get("cgst_amount")),
            "SGST":            _safe_num(f.get("sgst_amount")),
            "IGST":            _safe_num(f.get("igst_amount")),
            "Total":           _safe_num(f.get("total_amount")),
            "ITC Eligible":    str(f.get("itc_eligible", "N/A")),
        })

    df = pd.DataFrame(rows)
    df.to_excel(writer, sheet_name="Invoices", index=False)
    ws = writer.sheets["Invoices"]
    for col_num, col_name in enumerate(df.columns):
        ws.write(0, col_num, col_name, hdr_fmt)
    for col_idx, col in enumerate(["Taxable Amt", "CGST", "SGST", "IGST", "Total"]):
        df_col_idx = df.columns.get_loc(col)
        for row_idx in range(len(df)):
            ws.write(row_idx + 1, df_col_idx, df.iloc[row_idx][col], money_fmt)
    ws.set_column("A:A", 30)
    ws.set_column("B:B", 18)
    ws.set_column("E:E", 28)
    ws.set_column("F:F", 20)


# ── utils ──────────────────────────────────────────────────────────────────

def _safe_num(v) -> float:
    try:
        return float(v) if v not in (None, "", "null") else 0.0
    except (TypeError, ValueError):
        return 0.0


def _key_detail(doc: dict) -> str:
    f = doc.get("fields", {})
    t = doc["type"]
    if t in ("SALES_INVOICE", "PURCHASE_INVOICE"):
        no    = f.get("invoice_number", "N/A")
        total = _safe_num(f.get("total_amount"))
        return f"Invoice #{no}  |  Total: Rs.{total:,.0f}"
    if t == "GSTR_1":
        return f"Period: {f.get('period', 'N/A')}  |  Tax: Rs.{_safe_num(f.get('total_tax')):,.0f}"
    if t == "GSTR_3B":
        return f"Period: {f.get('period', 'N/A')}  |  Net payable: Rs.{_safe_num(f.get('net_tax_payable')):,.0f}"
    if t == "BANK_STATEMENT":
        return f"A/C: {f.get('account_number', 'N/A')}  |  Closing: Rs.{_safe_num(f.get('closing_balance')):,.0f}"
    if t == "TDS_CERTIFICATE":
        return f"PAN: {f.get('deductee_pan', 'N/A')}  |  TDS: Rs.{_safe_num(f.get('tds_deducted')):,.0f}"
    return ""


# ── Sales Vouching Report ───────────────────────────────────────────────────

def generate_vouching_report(results: list) -> bytes:
    """Generate Excel audit report for Sales Vouching results."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        wb = writer.book

        hdr   = wb.add_format({"bold": True, "bg_color": "#0f3460", "font_color": "white", "border": 1, "align": "center"})
        title = wb.add_format({"bold": True, "font_size": 15, "font_color": "#0f3460"})
        pass_fmt = wb.add_format({"bg_color": "#e8f5e9", "border": 1})
        fail_fmt = wb.add_format({"bg_color": "#ffebee", "border": 1})
        yel_fmt  = wb.add_format({"bg_color": "#fff9c4", "border": 1})
        norm     = wb.add_format({"border": 1})

        # ── Summary sheet ──────────────────────────────────────────
        ws = wb.add_worksheet("Summary")
        writer.sheets["Summary"] = ws
        ws.set_column("A:A", 35)
        ws.set_column("B:B", 18)

        ws.write("A1", "AuditPilot — Sales Vouching Report", title)
        ws.write("A2", f"Generated: {datetime.now().strftime('%d %b %Y  %H:%M')}")

        pass_r  = [r for r in results if r.status == "PASS"]
        fail_r  = [r for r in results if r.status == "FAIL"]
        high_r  = [r for r in fail_r if any(i.severity == "HIGH" for i in r.issues)]

        data = [
            ("Total Transactions",     len(results)),
            ("Fully Verified (PASS)",  len(pass_r)),
            ("Exceptions (FAIL)",      len(fail_r)),
            ("High Risk",              len(high_r)),
        ]
        for row_i, (label, val) in enumerate(data, start=4):
            ws.write(row_i, 0, label)
            ws.write(row_i, 1, val)

        # ── All transactions sheet ─────────────────────────────────
        txn_rows = []
        for r in results:
            issue_text = "; ".join(i.check.replace("_", " ") for i in r.issues) if r.issues else "—"
            details    = " | ".join(f"{i.expected} vs {i.found}" for i in r.issues) if r.issues else "—"
            txn_rows.append({
                "TXN":           f"TXN{r.seq:03d}",
                "PO No":         r.po_no,
                "SO No":         r.so_no,
                "DC No":         r.dc_no,
                "Invoice No":    r.invoice_no,
                "Customer":      r.customer,
                "Taxable Amt":   r.taxable_amt,
                "Status":        r.status,
                "Issues":        issue_text,
                "Detail":        details,
            })
        df = pd.DataFrame(txn_rows)
        df.to_excel(writer, sheet_name="All Transactions", index=False)
        ws2 = writer.sheets["All Transactions"]
        for c, col_name in enumerate(df.columns):
            ws2.write(0, c, col_name, hdr)
        status_col = df.columns.get_loc("Status")
        for row_i, status in enumerate(df["Status"], start=1):
            fmt = pass_fmt if status == "PASS" else fail_fmt
            for col_i in range(len(df.columns)):
                ws2.write(row_i, col_i, df.iloc[row_i - 1, col_i], fmt)
        ws2.set_column("A:A", 10); ws2.set_column("B:F", 14)
        ws2.set_column("G:G", 16); ws2.set_column("H:H", 10)
        ws2.set_column("I:I", 40); ws2.set_column("J:J", 50)

        # ── Exceptions only sheet ──────────────────────────────────
        exc_rows = []
        for r in fail_r:
            for issue in r.issues:
                exc_rows.append({
                    "TXN":        f"TXN{r.seq:03d}",
                    "Invoice No": r.invoice_no,
                    "Customer":   r.customer,
                    "Severity":   issue.severity,
                    "Check":      issue.check.replace("_", " "),
                    "Description": issue.description,
                    "Expected":   issue.expected,
                    "Found":      issue.found,
                })
        if exc_rows:
            df_exc = pd.DataFrame(exc_rows)
            df_exc.to_excel(writer, sheet_name="Exceptions", index=False)
            ws3 = writer.sheets["Exceptions"]
            for c, col_name in enumerate(df_exc.columns):
                ws3.write(0, c, col_name, hdr)
            sev_fmts = {"HIGH": fail_fmt, "MEDIUM": yel_fmt, "LOW": pass_fmt}
            for row_i, sev in enumerate(df_exc["Severity"], start=1):
                fmt = sev_fmts.get(sev, norm)
                for col_i in range(len(df_exc.columns)):
                    ws3.write(row_i, col_i, df_exc.iloc[row_i - 1, col_i], fmt)
            ws3.set_column("A:C", 14); ws3.set_column("D:D", 10)
            ws3.set_column("E:E", 30); ws3.set_column("F:F", 55)
            ws3.set_column("G:H", 35)

    return buf.getvalue()
