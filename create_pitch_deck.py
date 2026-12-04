# -*- coding: utf-8 -*-
"""
AuditPilot — Hackathon Pitch Deck Generator
India Runs Hackathon by Redrob AI — Track 1 Ideathon, Challenge 1: The AI Systems Architect
Generates a 12-slide widescreen .pptx using python-pptx only.
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------------- palette
BG      = RGBColor(0x0F, 0x0C, 0x29)   # deep navy
CARD    = RGBColor(0x1A, 0x17, 0x45)   # card bg
ORANGE  = RGBColor(0xF7, 0x97, 0x1E)   # primary accent
RED     = RGBColor(0xE5, 0x39, 0x35)   # danger
GREEN   = RGBColor(0x43, 0xA0, 0x47)   # success
BLUE    = RGBColor(0x26, 0x8B, 0xD2)   # blue
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
BODY    = RGBColor(0xCC, 0xCC, 0xFF)   # light lavender
MUTED   = RGBColor(0x88, 0x88, 0xAA)
DARKTXT = RGBColor(0x0F, 0x0C, 0x29)
CARD2   = RGBColor(0x24, 0x20, 0x5A)   # lighter card
DARKROW = RGBColor(0x14, 0x12, 0x38)
REDBG   = RGBColor(0x2A, 0x12, 0x1E)
GREENBG = RGBColor(0x14, 0x2A, 0x1C)

SW, SH = Inches(13.33), Inches(7.5)

prs = Presentation()
prs.slide_width = SW
prs.slide_height = SH
BLANK = prs.slide_layouts[6]

# ---------------------------------------------------------------- helpers
def add_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    bg.shadow.inherit = False
    return s

def rect(slide, x, y, w, h, fill=CARD, line=None, line_w=None, rounded=True):
    shp_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shp_type, x, y, w, h)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = line_w or Pt(1)
    shp.shadow.inherit = False
    if rounded:
        try:
            shp.adjustments[0] = 0.08
        except Exception:
            pass
    return shp

def txt(slide, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
        space_after=4, line_spacing=None, wrap=True):
    """runs: list of paragraphs; each paragraph is a list of (text, size, color, bold)
       tuples, or a single tuple for a one-run paragraph."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Pt(2)
    tf.margin_top = tf.margin_bottom = Pt(1)
    first = True
    for para in runs:
        if isinstance(para, tuple):
            para = [para]
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.space_after = Pt(space_after)
        if line_spacing:
            p.line_spacing = line_spacing
        for (t, size, color, bold) in para:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            r.font.name = "Segoe UI"
    return tb

def pill(slide, x, y, w, h, text, fill, text_color=DARKTXT, size=11, bold=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    try:
        shp.adjustments[0] = 0.5
    except Exception:
        pass
    tf = shp.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = text_color
    r.font.name = "Segoe UI"
    return shp

def arrow(slide, x, y, w, h, color=ORANGE):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp

def down_arrow(slide, x, y, w, h, color=ORANGE):
    shp = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp

def header(slide, kicker, title, accent=ORANGE):
    """Standard slide header: accent bar + kicker + big title."""
    rect(slide, Inches(0.55), Inches(0.42), Inches(0.09), Inches(0.95),
         fill=accent, rounded=False)
    txt(slide, Inches(0.82), Inches(0.38), Inches(11.8), Inches(0.35),
        [(kicker.upper(), 13, accent, True)])
    txt(slide, Inches(0.80), Inches(0.68), Inches(11.9), Inches(0.75),
        [(title, 32, WHITE, True)])

def footer(slide, n):
    txt(slide, Inches(0.55), Inches(7.08), Inches(9.0), Inches(0.3),
        [[("AuditPilot", 10, ORANGE, True),
          ("  •  India Runs Hackathon — Redrob AI  •  Ideathon • Challenge 1",
           10, MUTED, False)]])
    txt(slide, Inches(12.3), Inches(7.08), Inches(0.7), Inches(0.3),
        [("{:02d} / 12".format(n), 10, MUTED, False)], align=PP_ALIGN.RIGHT)

# =================================================================
# SLIDE 1 — TITLE
# =================================================================
s = add_slide()
rect(s, 0, 0, SW, Inches(0.12), fill=ORANGE, rounded=False)
rect(s, 0, SH - Inches(0.12), SW, Inches(0.12), fill=ORANGE, rounded=False)
rect(s, Inches(11.9), Inches(0.7), Inches(1.9), Inches(1.9), fill=CARD)
rect(s, Inches(12.45), Inches(1.25), Inches(1.9), Inches(1.9), fill=CARD2)
rect(s, Inches(-0.6), Inches(4.0), Inches(1.7), Inches(1.7), fill=CARD)

pill(s, Inches(4.06), Inches(0.85), Inches(5.2), Inches(0.42),
     "IDEATHON  •  CHALLENGE 1: THE AI SYSTEMS ARCHITECT", ORANGE, DARKTXT, 12)

txt(s, Inches(0.5), Inches(1.55), Inches(12.33), Inches(1.5),
    [(u"AuditPilot", 72, WHITE, True)], align=PP_ALIGN.CENTER)
txt(s, Inches(0.5), Inches(2.85), Inches(12.33), Inches(0.6),
    [(u"Offline AI Co-Pilot for CA Firms", 28, ORANGE, True)], align=PP_ALIGN.CENTER)
txt(s, Inches(1.8), Inches(3.55), Inches(9.73), Inches(0.9),
    [(u"Local AI that reads invoices, GST returns, bank statements & TDS certificates, "
      u"cross-checks every number, and flags discrepancies — without a single byte leaving the office.",
      15, BODY, False)], align=PP_ALIGN.CENTER, line_spacing=1.2)

stats = [
    (u"400K+", u"CA Firms in India", BLUE),
    (u"6–8 hrs", u"Lost Daily per Intern", RED),
    (u"₹0", u"Offline Tools Exist Today", ORANGE),
    (u"100%", u"Offline • Zero Cloud", GREEN),
]
cw, gap, x0, y0 = Inches(2.85), Inches(0.25), Inches(0.72), Inches(4.75)
for i, (big, small, col) in enumerate(stats):
    x = x0 + i * (cw + gap)
    rect(s, x, y0, cw, Inches(1.55), fill=CARD)
    rect(s, x, y0, cw, Inches(0.09), fill=col, rounded=False)
    txt(s, x, y0 + Inches(0.24), cw, Inches(0.7),
        [(big, 32, col, True)], align=PP_ALIGN.CENTER)
    txt(s, x, y0 + Inches(0.95), cw, Inches(0.5),
        [(small, 12.5, BODY, False)], align=PP_ALIGN.CENTER)

txt(s, Inches(0.5), Inches(6.62), Inches(12.33), Inches(0.4),
    [[("Built by ", 12, MUTED, False), ("Sangram", 12, WHITE, True),
      ("  •  sangramlembe9696@gmail.com  •  India Runs Hackathon by Redrob AI",
       12, MUTED, False)]], align=PP_ALIGN.CENTER)

# =================================================================
# SLIDE 2 — THE PROBLEM
# =================================================================
s = add_slide()
header(s, "The Problem", "CA Firms Are Drowning in Manual Verification", RED)

lx, ly, lw = Inches(0.55), Inches(1.75), Inches(5.5)
rect(s, lx, ly, lw, Inches(4.15), fill=CARD)
txt(s, lx + Inches(0.3), ly + Inches(0.22), lw - Inches(0.6), Inches(0.4),
    [(u"Every month, clients dump bulk documents:", 15, WHITE, True)])
docs = [
    u"Sales & purchase invoices — hundreds of them",
    u"GST returns (GSTR-1, GSTR-3B)",
    u"Bank statements",
    u"TDS certificates (Form 16 / 16A)",
    u"Balance sheets & P&L statements",
    u"Payment vouchers & expense receipts",
]
yy = ly + Inches(0.78)
for d in docs:
    rect(s, lx + Inches(0.3), yy + Inches(0.07), Inches(0.13), Inches(0.13),
         fill=ORANGE, rounded=False)
    txt(s, lx + Inches(0.58), yy - Inches(0.05), lw - Inches(0.9), Inches(0.4),
        [(d, 13.5, BODY, False)])
    yy += Inches(0.47)
txt(s, lx + Inches(0.3), yy + Inches(0.05), lw - Inches(0.6), Inches(0.6),
    [(u"An intern must read, total, match and reconcile every single one — by hand.",
      13, MUTED, False)], line_spacing=1.15)

pains = [
    (u"6–8 hrs / day", u"One intern, every day, spent only on ticking & totalling documents."),
    (u"100% Manual", u"Read → add up → compare → reconcile. Pure mechanical repetition."),
    (u"Data is Secret", u"PAN, GSTIN, bank details — legally too sensitive for any cloud AI."),
    (u"High Error Risk", u"Fatigue causes missed invoices, wrong totals, unnoticed mismatches."),
]
px0, py0 = Inches(6.35), Inches(1.75)
pw, ph, pg = Inches(3.15), Inches(1.95), Inches(0.25)
for i, (t, d) in enumerate(pains):
    x = px0 + (i % 2) * (pw + pg)
    y = py0 + (i // 2) * (ph + pg)
    rect(s, x, y, pw, ph, fill=CARD, line=RED, line_w=Pt(1.25))
    rect(s, x, y, Inches(0.09), ph, fill=RED, rounded=False)
    txt(s, x + Inches(0.28), y + Inches(0.18), pw - Inches(0.45), Inches(0.45),
        [(t, 18, RED, True)])
    txt(s, x + Inches(0.28), y + Inches(0.68), pw - Inches(0.5), Inches(1.2),
        [(d, 12.5, BODY, False)], line_spacing=1.15)

qy = Inches(6.1)
rect(s, Inches(0.55), qy, Inches(12.23), Inches(0.8), fill=REDBG)
rect(s, Inches(0.55), qy, Inches(0.09), Inches(0.8), fill=RED, rounded=False)
txt(s, Inches(0.9), qy + Inches(0.14), Inches(11.7), Inches(0.55),
    [[(u"“This is pure mechanical work. It kills learning time. It causes errors. ",
       16, WHITE, False),
      (u"It is 100% automatable.”", 16, ORANGE, True)]],
    anchor=MSO_ANCHOR.MIDDLE)
footer(s, 2)

# =================================================================
# SLIDE 3 — THE GAP
# =================================================================
s = add_slide()
header(s, "The Gap", "Why Every Existing Option Fails CA Firms", ORANGE)

cols = [
    (u"Cloud AI Chatbots", RED, [
        u"Client PAN, GSTIN & bank data cannot legally or ethically go to a cloud server",
        u"CA firms will simply refuse — confidentiality is non-negotiable",
        u"No understanding of GSTR formats, TDS rules or vouching chains",
    ]),
    (u"Tally / Accounting Software", BLUE, [
        u"Records transactions — it does not verify them",
        u"Cannot read client PDFs, scans or bank statements",
        u"No cross-document reconciliation: invoice vs GSTR-1 vs bank",
    ]),
    (u"Generic OCR Tools", MUTED, [
        u"Extract raw text, understand nothing",
        u"No GST logic, no TDS logic, no GSTIN validation",
        u"Zero discrepancy detection — the actual job stays manual",
    ]),
]
cw, gap, x0, y0, chh = Inches(3.95), Inches(0.19), Inches(0.55), Inches(1.8), Inches(3.9)
for i, (title, col, points) in enumerate(cols):
    x = x0 + i * (cw + gap)
    rect(s, x, y0, cw, chh, fill=CARD)
    rect(s, x, y0, cw, Inches(0.1), fill=col, rounded=False)
    txt(s, x + Inches(0.28), y0 + Inches(0.28), cw - Inches(0.56), Inches(0.5),
        [(title, 18, WHITE, True)])
    pill(s, x + Inches(0.28), y0 + Inches(0.85), Inches(1.35), Inches(0.36),
         u"✕  FAILS", col if col is not MUTED else RGBColor(0x55, 0x55, 0x77), WHITE, 11)
    yy = y0 + Inches(1.45)
    for pt_ in points:
        txt(s, x + Inches(0.28), yy, Inches(0.3), Inches(0.3),
            [(u"✕", 13, col, True)])
        txt(s, x + Inches(0.6), yy, cw - Inches(0.88), Inches(0.85),
            [(pt_, 12.5, BODY, False)], line_spacing=1.12)
        yy += Inches(0.78)

by = Inches(6.0)
rect(s, Inches(0.55), by, Inches(12.23), Inches(0.85), fill=ORANGE)
txt(s, Inches(0.9), by, Inches(11.6), Inches(0.85),
    [[(u"AuditPilot fills the gap:  ", 19, DARKTXT, True),
      (u"offline AI + Indian tax logic + real cross-document verification.",
       17, DARKTXT, False)]],
    anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
footer(s, 3)

# =================================================================
# SLIDE 4 — SOLUTION
# =================================================================
s = add_slide()
header(s, "The Solution", "AuditPilot — Three Layers, One Click", GREEN)

layers = [
    (u"1  INGEST", BLUE,
     u"Upload any mix of PDF, Excel, CSV & TXT. Local OCR extracts text; a rule-based + AI "
     u"classifier identifies each document; fields are extracted (amounts, GSTINs, dates, tax values)."),
    (u"2  VERIFY", ORANGE,
     u"The verification engine cross-checks documents against each other: GST reconciliation, "
     u"TDS deducted vs deposited, bank balances — plus the full 6-document sales vouching chain "
     u"with 8 discrepancy checks."),
    (u"3  REPORT", GREEN,
     u"One-click Excel audit report: Summary, Documents, Discrepancies (HIGH / MEDIUM / LOW) "
     u"and Invoices — ready for the CA to review and act on."),
]
y0 = Inches(1.72)
for i, (tag, col, desc) in enumerate(layers):
    y = y0 + i * Inches(1.22)
    rect(s, Inches(0.55), y, Inches(12.23), Inches(1.05), fill=CARD)
    rect(s, Inches(0.55), y, Inches(0.09), Inches(1.05), fill=col, rounded=False)
    rect(s, Inches(0.82), y + Inches(0.26), Inches(1.75), Inches(0.52), fill=col)
    txt(s, Inches(0.82), y + Inches(0.30), Inches(1.75), Inches(0.45),
        [(tag, 16, DARKTXT if col is not BLUE else WHITE, True)], align=PP_ALIGN.CENTER)
    txt(s, Inches(2.85), y + Inches(0.12), Inches(9.7), Inches(0.85),
        [(desc, 13.5, BODY, False)], anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15)
    if i < 2:
        down_arrow(s, Inches(1.55), y + Inches(1.02), Inches(0.3), Inches(0.22), col)

txt(s, Inches(0.55), Inches(5.55), Inches(12.0), Inches(0.35),
    [(u"WHY IT WINS — 5 DIFFERENTIATORS", 13, ORANGE, True)])
diffs = [
    (u"100% Offline", GREEN), (u"Indian GST + TDS Logic", ORANGE),
    (u"6-Doc Chain Matching", BLUE), (u"Rule + AI Hybrid", ORANGE),
    (u"Excel-Native Output", GREEN),
]
dw, dg, dx0, dy = Inches(2.33), Inches(0.14), Inches(0.55), Inches(5.95)
for i, (t, col) in enumerate(diffs):
    x = dx0 + i * (dw + dg)
    rect(s, x, dy, dw, Inches(0.75), fill=CARD, line=col, line_w=Pt(1.5))
    txt(s, x + Inches(0.08), dy, dw - Inches(0.16), Inches(0.75),
        [(t, 13, WHITE, True)], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 4)

# =================================================================
# SLIDE 5 — TECHNICAL ARCHITECTURE
# =================================================================
s = add_slide()
header(s, "AI Systems Architecture", "Every Component Runs Locally", BLUE)

def arch_box(x, y, w, h, title, sub, col, title_size=13, sub_size=10.5):
    rect(s, x, y, w, h, fill=CARD, line=col, line_w=Pt(1.5))
    rect(s, x, y, w, Inches(0.07), fill=col, rounded=False)
    txt(s, x + Inches(0.08), y + Inches(0.12), w - Inches(0.16), Inches(0.35),
        [(title, title_size, WHITE, True)], align=PP_ALIGN.CENTER)
    txt(s, x + Inches(0.08), y + Inches(0.48), w - Inches(0.16), h - Inches(0.55),
        [(sub, sub_size, MUTED, False)], align=PP_ALIGN.CENTER, line_spacing=1.05)

r1y, bw, bh = Inches(1.85), Inches(2.15), Inches(1.15)
r1 = [
    (u"Document Upload", u"PDF • Excel • CSV • TXT", BLUE),
    (u"OCR Engine", u"pdfplumber + pandas", BLUE),
    (u"Doc Classifier", u"Rules first, LLM fallback", ORANGE),
    (u"Field Extractor", u"Amounts, GSTIN, dates", ORANGE),
    (u"Verification Engine", u"GST • TDS • Bank checks", GREEN),
]
gx = Inches(0.55)
step = Inches(2.55)
for i, (t, sub, col) in enumerate(r1):
    x = gx + i * step
    arch_box(x, r1y, bw, bh, t, sub, col)
    if i < 4:
        arrow(s, x + bw + Inches(0.03), r1y + Inches(0.45), Inches(0.34), Inches(0.26))

r2y = Inches(3.45)
r2 = [
    (u"Sales Vouching Engine", u"PO→SO→DC→Invoice→SR→GSTR-1  •  8 checks", GREEN,
     Inches(0.55), Inches(4.0)),
    (u"Report Generator", u"Excel (xlsxwriter) • 4 sheets", ORANGE,
     Inches(5.0), Inches(3.6)),
    (u"Streamlit UI", u"4 tabs • runs in local browser", BLUE,
     Inches(9.05), Inches(3.73)),
]
for (t, sub, col, x, w) in r2:
    arch_box(x, r2y, w, Inches(1.0), t, sub, col)
arrow(s, Inches(4.58), r2y + Inches(0.37), Inches(0.36), Inches(0.26))
arrow(s, Inches(8.65), r2y + Inches(0.37), Inches(0.36), Inches(0.26))
down_arrow(s, Inches(11.6), Inches(3.02), Inches(0.3), Inches(0.4), GREEN)

r3y = Inches(4.85)
rect(s, Inches(0.55), r3y, Inches(7.6), Inches(1.35), fill=GREENBG,
     line=GREEN, line_w=Pt(2))
txt(s, Inches(0.85), r3y + Inches(0.15), Inches(7.1), Inches(0.4),
    [[(u"LOCAL AI — OLLAMA", 16, GREEN, True),
      (u"    deepseek-r1:1.5b  /  llama3.1:8b", 13, BODY, False)]])
txt(s, Inches(0.85), r3y + Inches(0.62), Inches(7.1), Inches(0.65),
    [(u"LLM is a fallback only — 70% of documents are classified by fast rule-based "
      u"keywords. Runs on any Windows laptop; scales up on GPU workstations.",
      12, BODY, False)], line_spacing=1.15)

rect(s, Inches(8.45), r3y, Inches(4.33), Inches(1.35), fill=REDBG,
     line=RED, line_w=Pt(2))
txt(s, Inches(8.75), r3y + Inches(0.15), Inches(3.8), Inches(0.4),
    [(u"ZERO CLOUD", 16, RED, True)])
txt(s, Inches(8.75), r3y + Inches(0.6), Inches(3.8), Inches(0.65),
    [(u"No internet. No API keys. No data ever leaves the firm's computer.",
      12, BODY, False)], line_spacing=1.15)

txt(s, Inches(0.55), Inches(6.4), Inches(12.2), Inches(0.4),
    [[(u"Stack:  ", 12.5, ORANGE, True),
      (u"Python 3.12 • Streamlit • Ollama • pdfplumber • pandas • xlsxwriter",
       12.5, BODY, False)]], align=PP_ALIGN.CENTER)
footer(s, 5)

# =================================================================
# SLIDE 6 — INNOVATION
# =================================================================
s = add_slide()
header(s, "Innovation", "Four Ideas No One Else Has Combined", ORANGE)

cards = [
    (u"Offline-First AI", GREEN, u"PRIVACY BY DESIGN",
     u"The first audit-verification AI for CA firms that runs entirely on local hardware. "
     u"Sensitive PAN / GSTIN / bank data physically cannot leak — there is no network call to make."),
    (u"Rule-Based + LLM Hybrid", ORANGE, u"FAST & CHEAP",
     u"70% of documents are classified instantly by keyword rules. The local LLM is used only "
     u"as a fallback for unusual documents — fast even on low-spec laptops, no GPU required."),
    (u"6-Document Chain Matching", BLUE, u"DEEP VERIFICATION",
     u"Traces every transaction end-to-end: PO → SO → Delivery Challan → Invoice → "
     u"Sales Register → GSTR-1. A break anywhere in the chain is flagged automatically."),
    (u"India-Specific AI", ORANGE, u"BUILT FOR BHARAT",
     u"GST rate logic (CGST/SGST/IGST), TDS reconciliation, 15-char GSTIN validation with "
     u"state codes, Tally formats — with Hindi OCR for scanned documents on the roadmap."),
]
cw2, chh2, gp = Inches(6.0), Inches(2.3), Inches(0.24)
x0, y0 = Inches(0.55), Inches(1.8)
for i, (t, col, tag, desc) in enumerate(cards):
    x = x0 + (i % 2) * (cw2 + gp)
    y = y0 + (i // 2) * (chh2 + gp)
    rect(s, x, y, cw2, chh2, fill=CARD)
    rect(s, x, y, Inches(0.09), chh2, fill=col, rounded=False)
    txt(s, x + Inches(0.32), y + Inches(0.2), Inches(3.9), Inches(0.45),
        [(t, 18, WHITE, True)])
    pill(s, x + cw2 - Inches(1.85), y + Inches(0.24), Inches(1.6), Inches(0.34),
         tag, col, DARKTXT if col is not BLUE else WHITE, 9.5)
    txt(s, x + Inches(0.32), y + Inches(0.78), cw2 - Inches(0.6), Inches(1.45),
        [(desc, 13, BODY, False)], line_spacing=1.2)
footer(s, 6)

# =================================================================
# SLIDE 7 — USER JOURNEY
# =================================================================
s = add_slide()
header(s, "User Journey", "From Document Dump to Audit Report in Minutes", BLUE)

steps = [
    (u"1", u"Receive", u"Client sends monthly documents — PDFs, Excel, scans", BLUE),
    (u"2", u"Upload", u"Intern drags all files into AuditPilot — no sorting needed", BLUE),
    (u"3", u"Process", u"Local AI classifies, extracts & cross-verifies everything", ORANGE),
    (u"4", u"Review", u"Discrepancy list appears, ranked HIGH / MEDIUM / LOW", ORANGE),
    (u"5", u"Report", u"One click → Excel audit report for the CA to sign off", GREEN),
]
sw_, sg, sx0, sy = Inches(2.28), Inches(0.22), Inches(0.55), Inches(1.85)
for i, (num, t, d, col) in enumerate(steps):
    x = sx0 + i * (sw_ + sg)
    rect(s, x, sy, sw_, Inches(2.1), fill=CARD)
    rect(s, x, sy, sw_, Inches(0.08), fill=col, rounded=False)
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(0.86), sy + Inches(0.22),
                              Inches(0.55), Inches(0.55))
    circ.fill.solid(); circ.fill.fore_color.rgb = col; circ.line.fill.background()
    circ.shadow.inherit = False
    pc = circ.text_frame.paragraphs[0]; pc.alignment = PP_ALIGN.CENTER
    rc = pc.add_run(); rc.text = num; rc.font.size = Pt(20); rc.font.bold = True
    rc.font.color.rgb = DARKTXT if col is not BLUE else WHITE; rc.font.name = "Segoe UI"
    txt(s, x + Inches(0.1), sy + Inches(0.85), sw_ - Inches(0.2), Inches(0.4),
        [(t, 17, WHITE, True)], align=PP_ALIGN.CENTER)
    txt(s, x + Inches(0.15), sy + Inches(1.28), sw_ - Inches(0.3), Inches(0.8),
        [(d, 11.5, BODY, False)], align=PP_ALIGN.CENTER, line_spacing=1.1)
    if i < 4:
        arrow(s, x + sw_ + Inches(0.005), sy + Inches(0.9), Inches(0.21), Inches(0.28))

by = Inches(4.35)
rect(s, Inches(0.55), by, Inches(5.55), Inches(1.85), fill=REDBG, line=RED, line_w=Pt(1.5))
txt(s, Inches(0.85), by + Inches(0.15), Inches(5.0), Inches(0.4),
    [(u"BEFORE — Manual", 16, RED, True)])
for j, b in enumerate([u"Intern reads & totals every invoice by hand",
                       u"Reconciliation across documents in Excel",
                       u"Errors slip through; learning time destroyed"]):
    txt(s, Inches(0.85), by + Inches(0.58) + j * Inches(0.38), Inches(5.0), Inches(0.35),
        [[(u"✕  ", 12.5, RED, True), (b, 12.5, BODY, False)]])

rect(s, Inches(7.2), by, Inches(5.55), Inches(1.85), fill=GREENBG, line=GREEN, line_w=Pt(1.5))
txt(s, Inches(7.5), by + Inches(0.15), Inches(5.0), Inches(0.4),
    [(u"AFTER — AuditPilot", 16, GREEN, True)])
for j, b in enumerate([u"Drag, drop, done — AI does the mechanical work",
                       u"Every mismatch surfaced automatically with severity",
                       u"Intern reviews findings & learns real audit judgement"]):
    txt(s, Inches(7.5), by + Inches(0.58) + j * Inches(0.38), Inches(5.0), Inches(0.35),
        [[(u"✓  ", 12.5, GREEN, True), (b, 12.5, BODY, False)]])

arrow(s, Inches(6.25), by + Inches(0.72), Inches(0.8), Inches(0.42), color=ORANGE)

rect(s, Inches(3.8), Inches(6.42), Inches(5.73), Inches(0.58), fill=ORANGE)
txt(s, Inches(3.8), Inches(6.42), Inches(5.73), Inches(0.58),
    [(u"6–8 hours   →   2–3 minutes", 20, DARKTXT, True)],
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 7)

# =================================================================
# SLIDE 8 — WHAT'S ALREADY BUILT
# =================================================================
s = add_slide()
header(s, "Traction", "Not an Idea — a Working MVP", GREEN)

lx, ly = Inches(0.55), Inches(1.7)
rect(s, lx, ly, Inches(5.7), Inches(2.15), fill=CARD)
txt(s, lx + Inches(0.28), ly + Inches(0.16), Inches(5.2), Inches(0.35),
    [(u"4 Working Modules", 16, GREEN, True)])
mods = [
    (u"Ingestion", u"OCR + classifier + field extractor"),
    (u"Verification", u"GST / TDS / bank cross-checks"),
    (u"Sales Vouching", u"6-document chain matcher"),
    (u"Reporting", u"4-sheet Excel report generator"),
]
for j, (m, d) in enumerate(mods):
    yy = ly + Inches(0.6) + j * Inches(0.37)
    txt(s, lx + Inches(0.28), yy, Inches(5.3), Inches(0.34),
        [[(u"✓  ", 13, GREEN, True), (m + u" — ", 13, WHITE, True),
          (d, 12.5, BODY, False)]])

rect(s, lx, Inches(4.05), Inches(5.7), Inches(2.75), fill=CARD)
txt(s, lx + Inches(0.28), Inches(4.2), Inches(5.2), Inches(0.35),
    [(u"8 Discrepancy Checks — Live Today", 16, ORANGE, True)])
checks = [u"GST_SR_MISMATCH", u"PO_SO_AMT_MISMATCH", u"DC_QTY_EXCESS",
          u"INVOICE_MISSING_GSTR1", u"GSTIN_MISMATCH", u"DUPLICATE_INVOICE_NO",
          u"SR_TAXABLE_MISMATCH", u"TIMING_MISMATCH"]
for j, c in enumerate(checks):
    col_i, row_i = j % 2, j // 2
    pill(s, lx + Inches(0.28) + col_i * Inches(2.72), Inches(4.68) + row_i * Inches(0.5),
         Inches(2.55), Inches(0.38), c, CARD2, BODY, 10, bold=False)

# RIGHT: Streamlit wireframe mockup
mx, my, mw, mh = Inches(6.6), Inches(1.7), Inches(6.18), Inches(5.1)
rect(s, mx, my, mw, mh, fill=CARD2, line=BLUE, line_w=Pt(1.5))
rect(s, mx, my, mw, Inches(0.42), fill=DARKROW, rounded=False)
for k, dot in enumerate([RED, ORANGE, GREEN]):
    d = s.shapes.add_shape(MSO_SHAPE.OVAL, mx + Inches(0.18) + k * Inches(0.26),
                           my + Inches(0.13), Inches(0.16), Inches(0.16))
    d.fill.solid(); d.fill.fore_color.rgb = dot; d.line.fill.background()
    d.shadow.inherit = False
txt(s, mx + Inches(1.1), my + Inches(0.06), Inches(4.5), Inches(0.32),
    [(u"localhost:8501 — AuditPilot", 11, MUTED, False)])
txt(s, mx + Inches(0.3), my + Inches(0.55), Inches(5.5), Inches(0.35),
    [(u"AuditPilot — Results", 15, WHITE, True)])
tabs = [(u"Upload", False), (u"Results", True), (u"Report", False), (u"Vouching", False)]
for k, (t, active) in enumerate(tabs):
    pill(s, mx + Inches(0.3) + k * Inches(1.25), my + Inches(1.0), Inches(1.12),
         Inches(0.32), t, ORANGE if active else CARD,
         DARKTXT if active else MUTED, 10)
txt(s, mx + Inches(0.3), my + Inches(1.45), Inches(5.5), Inches(0.32),
    [(u"⚠  5 discrepancies found across 12 documents", 12, WHITE, True)])
rows = [
    (u"HIGH",   RED,    u"Invoice INV-1023 missing from GSTR-1 — ₹1,18,000"),
    (u"HIGH",   RED,    u"GSTIN mismatch: Invoice vs GSTR-1 (27AA… vs 29AA…)"),
    (u"HIGH",   RED,    u"Duplicate invoice number INV-1041 used twice"),
    (u"MEDIUM", ORANGE, u"Sales Register taxable ₹52,400 ≠ Invoice ₹54,200"),
    (u"MEDIUM", ORANGE, u"DC quantity 120 exceeds SO quantity 100 (SO-0017)"),
]
for k, (sev, col, dsc) in enumerate(rows):
    ry = my + Inches(1.9) + k * Inches(0.56)
    rect(s, mx + Inches(0.3), ry, mw - Inches(0.6), Inches(0.46), fill=DARKROW)
    pill(s, mx + Inches(0.42), ry + Inches(0.07), Inches(0.95), Inches(0.32),
         sev, col, WHITE if col is RED else DARKTXT, 10)
    txt(s, mx + Inches(1.55), ry + Inches(0.05), mw - Inches(2.0), Inches(0.36),
        [(dsc, 11, BODY, False)], anchor=MSO_ANCHOR.MIDDLE)
rect(s, mx + Inches(0.3), my + Inches(4.62), Inches(2.5), Inches(0.36), fill=GREEN)
txt(s, mx + Inches(0.3), my + Inches(4.62), Inches(2.5), Inches(0.36),
    [(u"⬇  Download Excel Report", 10.5, WHITE, True)],
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
txt(s, mx + Inches(3.0), my + Inches(4.62), Inches(3.0), Inches(0.36),
    [(u"Wireframe of the live Streamlit MVP", 10, MUTED, False)],
    anchor=MSO_ANCHOR.MIDDLE)
footer(s, 8)

# =================================================================
# SLIDE 9 — WIN-WIN BUSINESS MODEL
# =================================================================
s = add_slide()
header(s, "Business Model", "Everyone in the Chain Wins", ORANGE)

wins = [
    (u"CA Firm", GREEN, u"SAVES ₹15–20L / YEAR",
     [u"Frees 6–8 intern-hours daily", u"Fewer errors → fewer notices",
      u"More clients, same team size", u"Pays ₹2K–5K/mo — trivial vs savings"]),
    (u"CA Intern", BLUE, u"LEARNS REAL CA WORK",
     [u"Escapes mechanical ticking work", u"Reviews AI findings — builds judgement",
      u"Time shifts to analysis & advisory", u"Better articleship, better CAs"]),
    (u"Sangram (Builder)", ORANGE, u"RECURRING SAAS REVENUE",
     [u"₹2,000–5,000 per firm per month", u"400K+ firm market, zero competitors",
      u"Offline install → near-zero infra cost", u"First customer already waiting"]),
    (u"CA's Client", GREEN, u"BETTER, SAFER SERVICE",
     [u"Faster turnaround on filings", u"Discrepancies caught before penalties",
      u"Financial data never leaves the firm", u"Zero cloud exposure of PAN / GSTIN"]),
]
cw3, chh3, gp3 = Inches(2.98), Inches(4.35), Inches(0.11)
x0, y0 = Inches(0.55), Inches(1.8)
for i, (who, col, tag, points) in enumerate(wins):
    x = x0 + i * (cw3 + gp3)
    rect(s, x, y0, cw3, chh3, fill=CARD)
    rect(s, x, y0, cw3, Inches(0.09), fill=col, rounded=False)
    txt(s, x + Inches(0.22), y0 + Inches(0.22), cw3 - Inches(0.44), Inches(0.4),
        [(who, 18, WHITE, True)], align=PP_ALIGN.CENTER)
    pill(s, x + Inches(0.3), y0 + Inches(0.72), cw3 - Inches(0.6), Inches(0.36),
         tag, col, DARKTXT if col is not BLUE else WHITE, 10)
    yy = y0 + Inches(1.32)
    for p_ in points:
        txt(s, x + Inches(0.24), yy, Inches(0.3), Inches(0.3),
            [(u"✓", 12, col, True)])
        txt(s, x + Inches(0.52), yy, cw3 - Inches(0.75), Inches(0.75),
            [(p_, 11.5, BODY, False)], line_spacing=1.1)
        yy += Inches(0.72)

rect(s, Inches(0.55), Inches(6.35), Inches(12.23), Inches(0.6), fill=CARD2)
txt(s, Inches(0.55), Inches(6.35), Inches(12.23), Inches(0.6),
    [[(u"A tool the firm profits from, the intern loves, and the client trusts — ",
       14, BODY, False), (u"that's a product that sells itself.", 14, ORANGE, True)]],
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 9)

# =================================================================
# SLIDE 10 — REVENUE & MARKET
# =================================================================
s = add_slide()
header(s, "Market & Revenue", "A Huge, Untouched Market", GREEN)

mstats = [
    (u"400K+", u"CA firms in India", BLUE),
    (u"1.5M", u"CA students & interns", ORANGE),
    (u"0", u"Offline AI tools today", RED),
    (u"₹2–5K", u"Per firm / month", GREEN),
]
cw4, gp4, x0, y0 = Inches(2.95), Inches(0.14), Inches(0.55), Inches(1.75)
for i, (big, small, col) in enumerate(mstats):
    x = x0 + i * (cw4 + gp4)
    rect(s, x, y0, cw4, Inches(1.25), fill=CARD)
    rect(s, x, y0, Inches(0.09), Inches(1.25), fill=col, rounded=False)
    txt(s, x + Inches(0.15), y0 + Inches(0.15), cw4 - Inches(0.3), Inches(0.55),
        [(big, 28, col, True)], align=PP_ALIGN.CENTER)
    txt(s, x + Inches(0.15), y0 + Inches(0.75), cw4 - Inches(0.3), Inches(0.4),
        [(small, 12.5, BODY, False)], align=PP_ALIGN.CENTER)

ty = Inches(3.35)
txt(s, Inches(0.55), ty - Inches(0.08), Inches(9.5), Inches(0.35),
    [(u"REVENUE TRAJECTORY (SUBSCRIPTION MODEL)", 13, ORANGE, True)])
hdrs = [u"STAGE", u"FIRMS", u"MONTHLY REVENUE", u"ANNUAL ARR"]
colx = [Inches(0.55), Inches(4.45), Inches(6.35), Inches(9.55)]
colw = [Inches(3.9), Inches(1.9), Inches(3.2), Inches(3.23)]
hy = ty + Inches(0.35)
rect(s, Inches(0.55), hy, Inches(12.23), Inches(0.5), fill=CARD2, rounded=False)
for cx, cwid, htxt in zip(colx, colw, hdrs):
    txt(s, cx + Inches(0.2), hy + Inches(0.08), cwid - Inches(0.3), Inches(0.35),
        [(htxt, 12.5, ORANGE, True)])
rows = [
    (u"Pilot — Year 1 (H1)", u"25", u"₹75,000", u"₹9 Lakh", None),
    (u"Growth — Year 1", u"100", u"₹3,00,000", u"₹36 Lakh", GREEN),
    (u"Scale — Year 2", u"500", u"₹15,00,000", u"₹1.8 Crore", None),
    (u"Market Leader — Year 3", u"2,000", u"₹80,00,000", u"₹9.6 Crore", ORANGE),
]
ry = hy + Inches(0.5)
for stage, firms, mon, arr, hl in rows:
    fill = DARKROW if hl is None else CARD
    rect(s, Inches(0.55), ry, Inches(12.23), Inches(0.56), fill=fill, rounded=False,
         line=hl, line_w=Pt(1.5) if hl else None)
    vals = [stage, firms, mon, arr]
    for k, (cx, cwid, v) in enumerate(zip(colx, colw, vals)):
        emph = (k == 3)
        color = (hl or WHITE) if emph else (WHITE if k == 0 else BODY)
        txt(s, cx + Inches(0.2), ry + Inches(0.1), cwid - Inches(0.3), Inches(0.38),
            [(v, 13.5 if emph else 13, color, emph or k == 0)])
    ry += Inches(0.56)

txt(s, Inches(0.55), ry + Inches(0.18), Inches(12.23), Inches(0.5),
    [[(u"Even 0.5% market penetration = ₹9.6 Cr ARR.   ", 14, WHITE, True),
      (u"Offline install means near-zero server cost — revenue is almost pure margin.",
       13, MUTED, False)]])
footer(s, 10)

# =================================================================
# SLIDE 11 — ROADMAP
# =================================================================
s = add_slide()
header(s, "Roadmap", "From Working MVP to Market Leader", BLUE)

phases = [
    (u"NOW", u"MVP DONE ✓", GREEN, [
        u"Working Streamlit app",
        u"Classifier + extractor + verifier",
        u"6-doc sales vouching chain",
        u"8 discrepancy checks live",
        u"Excel report generator",
    ], u"Demo-ready today"),
    (u"Q3 2026", u"OFFLINE + MULTI-CLIENT", ORANGE, [
        u"Replace cloud API with Ollama",
        u"Hindi + scanned-doc OCR (Tesseract / EasyOCR)",
        u"SQLite client database (50–200 clients)",
        u"Monthly history per client",
    ], u"First paid pilot firm"),
    (u"Q4 2026", u"FULL CA WORKFLOW", BLUE, [
        u"Tally Prime import / export",
        u"Purchase vouching + payroll checks",
        u"PDF reports with firm letterhead",
        u"Windows .exe installer",
    ], u"25 paying firms"),
    (u"2027", u"SCALE", ORANGE, [
        u"Fixed assets & cash book modules",
        u"Multi-year, multi-firm support",
        u"CA community distribution channel",
        u"AI-generated audit observations",
    ], u"500+ firms across India"),
]
cw5, chh5, gp5 = Inches(2.98), Inches(4.4), Inches(0.11)
x0, y0 = Inches(0.55), Inches(1.8)
for i, (when, title, col, points, mile) in enumerate(phases):
    x = x0 + i * (cw5 + gp5)
    rect(s, x, y0, cw5, chh5, fill=CARD)
    rect(s, x, y0, cw5, Inches(0.09), fill=col, rounded=False)
    txt(s, x + Inches(0.22), y0 + Inches(0.2), cw5 - Inches(0.44), Inches(0.4),
        [(when, 20, col, True)])
    txt(s, x + Inches(0.22), y0 + Inches(0.68), cw5 - Inches(0.44), Inches(0.35),
        [(title, 12.5, WHITE, True)])
    yy = y0 + Inches(1.15)
    for p_ in points:
        rect(s, x + Inches(0.24), yy + Inches(0.08), Inches(0.1), Inches(0.1),
             fill=col, rounded=False)
        txt(s, x + Inches(0.46), yy - Inches(0.03), cw5 - Inches(0.68), Inches(0.62),
            [(p_, 11, BODY, False)], line_spacing=1.08)
        yy += Inches(0.56)
    pill(s, x + Inches(0.22), y0 + chh5 - Inches(0.58), cw5 - Inches(0.44), Inches(0.38),
         mile, CARD2, col, 10.5)
    if i < 3:
        arrow(s, x + cw5 - Inches(0.02), y0 + Inches(2.0), Inches(0.16), Inches(0.3))

txt(s, Inches(0.55), Inches(6.4), Inches(12.23), Inches(0.4),
    [[(u"First customer secured:  ", 13, WHITE, True),
      (u"a partner CA firm is ready to pilot AuditPilot on real client documents.",
       13, BODY, False)]], align=PP_ALIGN.CENTER)
footer(s, 11)

# =================================================================
# SLIDE 12 — CLOSING / VISION
# =================================================================
s = add_slide()
rect(s, 0, 0, SW, Inches(0.12), fill=ORANGE, rounded=False)
rect(s, 0, SH - Inches(0.12), SW, Inches(0.12), fill=ORANGE, rounded=False)
rect(s, Inches(11.9), Inches(0.6), Inches(1.9), Inches(1.9), fill=CARD)
rect(s, Inches(-0.5), Inches(5.2), Inches(1.6), Inches(1.6), fill=CARD)

txt(s, Inches(0.5), Inches(0.95), Inches(12.33), Inches(1.3),
    [(u"AuditPilot", 60, WHITE, True)], align=PP_ALIGN.CENTER)
txt(s, Inches(1.2), Inches(2.15), Inches(10.93), Inches(0.7),
    [(u"Give every CA intern in India their day back — without giving away a single byte of client data.",
      19, ORANGE, True)], align=PP_ALIGN.CENTER, line_spacing=1.15)

pillars = [
    (u"Offline AI", GREEN,
     u"100% local. Zero cloud. Client data never leaves the firm's computer."),
    (u"India-Specific", ORANGE,
     u"GST, TDS, GSTIN, Tally, Hindi documents — built for how Indian CA firms actually work."),
    (u"Real Savings", BLUE,
     u"6–8 hours of manual work → 2–3 minutes. ₹15–20L saved per firm, per year."),
]
pw2, pg2, x0, y0 = Inches(3.85), Inches(0.28), Inches(0.55), Inches(3.15)
for i, (t, col, d) in enumerate(pillars):
    x = x0 + i * (pw2 + pg2)
    rect(s, x, y0, pw2, Inches(1.95), fill=CARD, line=col, line_w=Pt(1.5))
    rect(s, x, y0, pw2, Inches(0.08), fill=col, rounded=False)
    txt(s, x + Inches(0.2), y0 + Inches(0.22), pw2 - Inches(0.4), Inches(0.45),
        [(t, 18, col, True)], align=PP_ALIGN.CENTER)
    txt(s, x + Inches(0.28), y0 + Inches(0.78), pw2 - Inches(0.56), Inches(1.05),
        [(d, 12.5, BODY, False)], align=PP_ALIGN.CENTER, line_spacing=1.18)

rect(s, Inches(3.3), Inches(5.5), Inches(6.73), Inches(0.72), fill=ORANGE)
txt(s, Inches(3.3), Inches(5.5), Inches(6.73), Inches(0.72),
    [(u"Let's automate the audit. Offline.", 22, DARKTXT, True)],
    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

txt(s, Inches(0.5), Inches(6.5), Inches(12.33), Inches(0.4),
    [[(u"Sangram", 14, WHITE, True),
      (u"   •   sangramlembe9696@gmail.com   •   India Runs Hackathon by Redrob AI — "
       u"Ideathon • Challenge 1: The AI Systems Architect", 13, MUTED, False)]],
    align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- save
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "AuditPilot_Pitch_Deck.pptx")
prs.save(OUT)
print("Saved: " + OUT)
print("Slides: {}".format(len(prs.slides._sldIdLst)))
