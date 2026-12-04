"""
Generates 50-transaction test dataset for AuditPilot Sales Vouching Tool.
42 clean transactions + 8 intentional mismatches (one of each type).

Run: python generate_data.py
"""
import csv
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent

CUSTOMERS = [
    ("Alpha Traders",       "27AAAAA1111A1Z5"),
    ("Beta Stores",         "27BBBBB2222B1Z5"),
    ("Gamma Retail",        "27CCCCC3333C1Z5"),
    ("Delta Sales",         "27DDDDD4444D1Z5"),
    ("Epsilon Mart",        "27EEEEE5555E1Z5"),
    ("Fusion Traders",      "27FFFFF6666F1Z5"),
    ("Galaxy World",        "27GGGGG7777G1Z5"),
    ("Horizon Sales",       "27HHHHH8888H1Z5"),
    ("Infinity Mart",       "27IIIII9999I1Z5"),
    ("Jupiter Retail",      "27JJJJJ0000J1Z5"),
    ("Kiran Agencies",      "29KKKKK1111K1Z5"),
    ("Lotus Distributors",  "07LLLLL2222L1Z5"),
    ("Metro Traders",       "29MMMMM3333M1Z5"),
    ("Nova Electronics",    "07NNNNN4444N1Z5"),
    ("Orbit Stores",        "24OOOOO5555O1Z5"),
]

# (product, rate_per_unit, realistic_b2b_qty)
PRODUCTS = [
    ("Laptop Bag",           500,   100),
    ("Mouse",                300,   200),
    ("Keyboard",             700,   150),
    ("Monitor 21in",        8000,    25),
    ("Webcam HD",           1500,    80),
    ("SSD 256GB",           4500,    60),
    ("Printer LaserJet",   12000,    15),
    ("Router WiFi",         2500,    90),
    ("Hard Disk 1TB",       5500,    40),
    ("UPS 1KVA",            7000,    30),
    ("Laptop 15in",        45000,    10),
    ("Network Switch",      3500,    50),
    ("Scanner A4",         18000,     8),
    ("Projector 3000L",    25000,     5),
    ("Headset BT",          2000,   120),
    ("Power Bank 20K",      1200,   200),
    ("USB Hub 4Port",        800,   300),
    ("Monitor 24in",        9500,    20),
    ("RAM 16GB",            2200,    75),
    ("Graphics Card",      28000,     6),
]

# ── Mismatch definitions ───────────────────────────────────────────────────
# TXN013 → GST in Sales Register wrong (12% instead of 18%)
# TXN019 → SO amount > PO amount by 50000
# TXN024 → DC qty dispatched > SO qty by 20
# TXN031 → Invoice missing from GSTR-1
# TXN037 → Wrong GSTIN in GSTR-1
# TXN042 → Duplicate invoice number (same number as TXN041)
# TXN046 → Sales Register taxable amount 25000 less than invoice
# TXN050 → Invoice dated in March but filed in GSTR-1 as Apr-2026
MISMATCHES = {13, 19, 24, 31, 37, 42, 46, 50}


def d(day, month="04", year="2026"):
    return f"{min(max(1, day), 28):02d}-{month}-{year}"


def main():
    po_rows, so_rows, dc_rows = [], [], []
    inv_rows, sr_rows, gstr_rows = [], [], []

    for i in range(1, 51):
        prod, rate, qty = PRODUCTS[(i - 1) % len(PRODUCTS)]
        cust, gstin    = CUSTOMERS[(i - 1) % len(CUSTOMERS)]
        taxable        = qty * rate
        gst_amt        = round(taxable * 0.18)
        total          = taxable + gst_amt
        day            = ((i - 1) % 25) + 1

        po_no  = f"PO{i:03d}"
        so_no  = f"SO{i:03d}"
        dc_no  = f"DC{i:03d}"
        inv_no = f"INV{i:03d}"
        vr_no  = f"VR{i:03d}"

        # ── PO (always clean) ──────────────────────────────────────
        po_rows.append(dict(
            PO_No=po_no, PO_Date=d(day), Customer_Name=cust,
            GSTIN=gstin, Product=prod, Qty=qty, Rate=rate, Taxable_Amt=taxable,
        ))

        # ── SO ────────────────────────────────────────────────────
        so_taxable = taxable + 50000 if i == 19 else taxable   # MISMATCH 2
        so_rows.append(dict(
            SO_No=so_no, PO_Ref=po_no, SO_Date=d(day),
            Customer_Name=cust, Qty=qty, Taxable_Amt=so_taxable,
        ))

        # ── DC ────────────────────────────────────────────────────
        dc_qty = qty + 20 if i == 24 else qty                  # MISMATCH 3
        dc_rows.append(dict(
            DC_No=dc_no, SO_Ref=so_no, Dispatch_Date=d(day + 1), Qty_Dispatched=dc_qty,
        ))

        # ── Invoice ───────────────────────────────────────────────
        actual_inv_no  = "INV041" if i == 42 else inv_no       # MISMATCH 6: Duplicate
        actual_inv_date = d(28, month="03") if i == 50 else d(day + 1)  # MISMATCH 8: Backdated
        inv_rows.append(dict(
            Invoice_No=actual_inv_no, DC_Ref=dc_no,
            Invoice_Date=actual_inv_date, Customer_Name=cust,
            GSTIN=gstin, Taxable_Amt=taxable,
            GST_Amt=gst_amt, Total_Invoice_Value=total,
        ))

        # ── Sales Register ────────────────────────────────────────
        sr_gst  = round(taxable * 0.12) if i == 13 else gst_amt  # MISMATCH 1: Wrong GST rate
        sr_tax  = taxable - 25000       if i == 46 else taxable   # MISMATCH 7: Lower taxable
        sr_rows.append(dict(
            Voucher_No=vr_no, Invoice_No=actual_inv_no,
            Entry_Date=d(day + 1), Customer_Name=cust,
            Taxable_Amt=sr_tax, GST_Amt=sr_gst, Total_Value=sr_tax + sr_gst,
        ))

        # ── GSTR-1 ────────────────────────────────────────────────
        if i == 31:
            continue                                               # MISMATCH 4: Missing entry

        gstr_gstin = "29ZZZZZ9999Z1Z5" if i == 37 else gstin     # MISMATCH 5: Wrong GSTIN
        gstr_rows.append(dict(
            GST_Invoice_No=actual_inv_no, GSTIN=gstr_gstin,
            Taxable_Amt=taxable, GST_Amt=gst_amt, Filing_Period="Apr-2026",
        ))

    _write("PO_Data.csv",       po_rows)
    _write("SO_Data.csv",       so_rows)
    _write("DC_Data.csv",       dc_rows)
    _write("Invoice_Data.csv",  inv_rows)
    _write("Sales_Register.csv",sr_rows)
    _write("GSTR1_Data.csv",    gstr_rows)

    print(f"PO={len(po_rows)}  SO={len(so_rows)}  DC={len(dc_rows)}  "
          f"INV={len(inv_rows)}  SR={len(sr_rows)}  GSTR1={len(gstr_rows)}")
    print(f"Expected mismatches: TXN013 TXN019 TXN024 TXN031 TXN037 TXN042 TXN046 TXN050")


def _write(filename, rows):
    if not rows:
        return
    path = OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  Wrote {path.name} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
