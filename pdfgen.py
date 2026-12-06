"""PDF generators for Campus Manager Pro (fee receipts, report cards, class lists).

Uses reportlab. Text is English-only: reportlab cannot shape Urdu (RTL) text
without extra libraries, so Urdu labels live in the Streamlit UI instead.
All functions return PDF bytes; reportlab is imported lazily so this module
imports cleanly even if reportlab is missing (callers show a friendly error).
"""
import io
from datetime import date

NAVY = (15 / 255, 42 / 255, 68 / 255)
TEAL = (14 / 255, 154 / 255, 139 / 255)
GREEN = (20 / 255, 83 / 255, 45 / 255)
LIGHT_BG = (234 / 255, 245 / 255, 236 / 255)
GREY = (90 / 255, 107 / 255, 125 / 255)

_ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
         "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
         "Seventeen", "Eighteen", "Nineteen"]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

def amount_in_words(amount):
    """Simple English words for a rupee amount (supports up to lakhs)."""
    try:
        n = int(round(float(amount)))
    except (TypeError, ValueError):
        return ""
    if n == 0:
        return "Zero Rupees Only"
    def under_1000(x):
        parts = []
        if x >= 100:
            parts.append(_ONES[x // 100] + " Hundred")
            x %= 100
        if x >= 20:
            parts.append(_TENS[x // 10] + ((" " + _ONES[x % 10]) if x % 10 else ""))
        elif x > 0:
            parts.append(_ONES[x])
        return " ".join(parts)
    parts = []
    if n >= 100000:
        parts.append(under_1000(n // 100000) + " Lakh")
        n %= 100000
    if n >= 1000:
        parts.append(under_1000(n // 1000) + " Thousand")
        n %= 1000
    if n > 0:
        parts.append(under_1000(n))
    return " ".join(parts) + " Rupees Only"

def _logo_image(logo_bytes, size=54):
    if not logo_bytes:
        return None
    try:
        from reportlab.platypus import Image as RLImage
        from reportlab.lib.utils import ImageReader
        return RLImage(ImageReader(io.BytesIO(logo_bytes)), width=size, height=size)
    except Exception:
        return None

def _header_table(academy_name, subtitle, logo_bytes):
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    name_style = ParagraphStyle("acad", fontName="Helvetica-Bold", fontSize=16, leading=19, textColor=colors.Color(*NAVY))
    sub_style = ParagraphStyle("sub", fontName="Helvetica", fontSize=9.5, leading=12, textColor=colors.Color(*GREY))
    text_cell = [Paragraph(academy_name, name_style), Paragraph(subtitle, sub_style)]
    logo = _logo_image(logo_bytes)
    if logo is not None:
        t = Table([[logo, text_cell]], colWidths=[62, 400])
    else:
        t = Table([[text_cell]], colWidths=[462])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 2, colors.Color(*TEAL)),
    ]))
    return t

def _footer(canvas, doc, academy_name):
    from reportlab.lib import colors
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.Color(*GREY))
    text = (f"{academy_name} • Campus Manager Pro • Powered by AVELLO • "
            f"Generated on {date.today().isoformat()}")
    cx = doc.pagesize[0] / 2
    canvas.drawCentredString(cx, 24, text)
    # Small AVELLO maker's-mark icon just left of the footer text (optional:
    # skipped silently if the asset module is unavailable).
    try:
        from avello_data import avello_icon_bytes
        from reportlab.lib.utils import ImageReader
        tw = canvas.stringWidth(text, "Helvetica", 7.5)
        canvas.drawImage(ImageReader(io.BytesIO(avello_icon_bytes())),
                         cx - tw / 2 - 14, 21.5, width=10, height=10,
                         preserveAspectRatio=True, mask="auto")
    except Exception:
        pass
    canvas.restoreState()

# ---------------- Fee receipt ----------------
def fee_receipt_pdf(academy_name, fee, logo_bytes=None):
    """fee: dict from db.get_fee_record(). Returns PDF bytes."""
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A5
    from reportlab.lib import colors

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A5, leftMargin=28, rightMargin=28, topMargin=24, bottomMargin=30,
                            title=f"Fee Receipt - {fee.get('name','')}")
    title_style = ParagraphStyle("rt", fontName="Helvetica-Bold", fontSize=13, leading=16,
                                 alignment=1, textColor=colors.Color(*NAVY))
    label_style = ParagraphStyle("lb", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.Color(*GREY))
    val_style = ParagraphStyle("vl", fontName="Helvetica", fontSize=10, leading=13, textColor=colors.Color(*NAVY))
    amt_style = ParagraphStyle("am", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.Color(*NAVY))

    due = float(fee.get("amount_due") or 0)
    paid = float(fee.get("amount_paid") or 0)
    balance = due - paid
    receipt_no = f"RCPT-{int(fee.get('id') or 0):05d}"
    issued = fee.get("paid_date") or date.today().isoformat()
    session_label = "School (Morning)" if fee.get("session_type") == "School" else "Academy (Evening)"

    story = [_header_table(academy_name, "Fee Receipt", logo_bytes), Spacer(1, 8),
             Paragraph("FEE RECEIPT", title_style), Spacer(1, 6)]
    rows = [
        [Paragraph("Receipt No", label_style), Paragraph(receipt_no, val_style),
         Paragraph("Date", label_style), Paragraph(str(issued), val_style)],
        [Paragraph("Student", label_style), Paragraph(str(fee.get("name", "")), val_style),
         Paragraph("Father", label_style), Paragraph(str(fee.get("father_name") or "-"), val_style)],
        [Paragraph("Class", label_style), Paragraph(f"{fee.get('class_name','')} {fee.get('section','')}".strip(), val_style),
         Paragraph("Session", label_style), Paragraph(session_label, val_style)],
        [Paragraph("Board", label_style), Paragraph(str(fee.get("board") or "-"), val_style),
         Paragraph("Fee Month", label_style), Paragraph(str(fee.get("month", "")), val_style)],
        [Paragraph("Amount Due", label_style), Paragraph(f"Rs {due:,.0f}", val_style),
         Paragraph("Method", label_style), Paragraph(str(fee.get("method") or "-"), val_style)],
        [Paragraph("Amount Paid", label_style), Paragraph(f"Rs {paid:,.0f}", amt_style),
         Paragraph("Balance", label_style), Paragraph(f"Rs {balance:,.0f}", amt_style)],
    ]
    t = Table(rows, colWidths=[72, 150, 72, 140])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.Color(*LIGHT_BG)),
        ("BOX", (0, 0), (-1, -1), 1, colors.Color(*TEAL)),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"In words: <b>{amount_in_words(paid)}</b>", val_style))
    if fee.get("note"):
        story.append(Paragraph(f"Note: {fee['note']}", val_style))
    story.append(Spacer(1, 26))
    sig = Table([[Paragraph("Received by: ______________________", val_style),
                  Paragraph("Signature: ______________________", val_style)]], colWidths=[215, 215])
    story.append(sig)
    story.append(Spacer(1, 8))
    story.append(Paragraph("Thank you! Please keep this receipt for your record.", label_style))
    doc.build(story, onFirstPage=lambda c, d: _footer(c, d, academy_name),
              onLaterPages=lambda c, d: _footer(c, d, academy_name))
    return buf.getvalue()

# ---------------- Report card ----------------
def report_card_pdf(academy_name, card, logo_bytes=None):
    """card: dict from db.student_report_card(). Returns PDF bytes."""
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors

    s = card["student"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=30, bottomMargin=36,
                            title=f"Report Card - {s.get('name','')}")
    title_style = ParagraphStyle("rt", fontName="Helvetica-Bold", fontSize=15, leading=18,
                                 alignment=1, textColor=colors.Color(*NAVY))
    label_style = ParagraphStyle("lb", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.Color(*GREY))
    val_style = ParagraphStyle("vl", fontName="Helvetica", fontSize=10, leading=13, textColor=colors.Color(*NAVY))
    head_style = ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=colors.Color(*NAVY))

    session_label = "School (Morning)" if s.get("session_type") == "School" else "Academy (Evening)"
    story = [_header_table(academy_name, "Student Report Card", logo_bytes), Spacer(1, 8),
             Paragraph(f"REPORT CARD — {card['month']}", title_style), Spacer(1, 8)]

    info = Table([
        [Paragraph("Student", label_style), Paragraph(str(s.get("name", "")), val_style),
         Paragraph("Father", label_style), Paragraph(str(s.get("father_name") or "-"), val_style)],
        [Paragraph("Class", label_style), Paragraph(f"{s.get('class_name','')} {s.get('section','')}".strip(), val_style),
         Paragraph("Session", label_style), Paragraph(session_label, val_style)],
        [Paragraph("Board", label_style), Paragraph(str(s.get("board") or "-"), val_style),
         Paragraph("Phone", label_style), Paragraph(str(s.get("phone") or "-"), val_style)],
    ], colWidths=[62, 175, 62, 175])
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.Color(*LIGHT_BG)),
        ("BOX", (0, 0), (-1, -1), 1, colors.Color(*TEAL)),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(info)
    story.append(Spacer(1, 12))

    am, ao = card["attendance_month"], card["attendance_overall"]
    story.append(Paragraph("Attendance", head_style))
    att = Table([
        [Paragraph("This Month", label_style), Paragraph(f"{am['pct']}%  ({am['present']}/{am['total']} days)", val_style),
         Paragraph("Overall", label_style), Paragraph(f"{ao['pct']}%  ({ao['present']}/{ao['total']} days)", val_style)],
    ], colWidths=[85, 155, 65, 169])
    att.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, colors.Color(0.75, 0.85, 0.8)),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(att)
    story.append(Spacer(1, 12))

    scope = "this month" if card["results_scope"] == "month" else "all tests"
    story.append(Paragraph(f"Test Results ({scope})", head_style))
    header = ["Date", "Subject", "Test", "Marks", "% Age", "Rank", "Grade"]
    data = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.5, textColor=colors.white)) for h in header]]
    cell = ParagraphStyle("td", fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.Color(*NAVY))
    from db import grade_for_percentage  # local import to avoid cycle at module load
    for r in card["results"]:
        data.append([
            Paragraph(str(r["test_date"]), cell),
            Paragraph(str(r["subject"]), cell),
            Paragraph(str(r["test_name"]), cell),
            Paragraph(f"{r['obtained']:g} / {r['total']:g}", cell),
            Paragraph(f"{r['percentage']:.1f}%", cell),
            Paragraph(f"{r['rank']} of {r['class_size']}" if r["rank"] else "-", cell),
            Paragraph(grade_for_percentage(r["percentage"]), cell),
        ])
    if len(data) == 1:
        data.append([Paragraph("No test results yet.", cell)] + [Paragraph("", cell)] * 6)
    rt = Table(data, colWidths=[70, 105, 105, 65, 50, 55, 42], repeatRows=1)
    rt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(*GREEN)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(*LIGHT_BG)]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(rt)
    story.append(Spacer(1, 8))
    avg = card["average_percentage"]
    story.append(Paragraph(
        f"Average: <b>{avg if avg is not None else '—'}%</b> &nbsp;&nbsp; Overall Grade: <b>{card['grade']}</b>",
        val_style))
    story.append(Spacer(1, 12))

    fs = card["fee_status"]
    story.append(Paragraph("Fee Status", head_style))
    fee_t = Table([
        [Paragraph("Month", label_style), Paragraph("Due", label_style), Paragraph("Paid", label_style),
         Paragraph("Balance", label_style), Paragraph("Status", label_style)],
        [Paragraph(str(fs["month"]), val_style), Paragraph(f"Rs {fs['due']:,.0f}", val_style),
         Paragraph(f"Rs {fs['paid']:,.0f}", val_style), Paragraph(f"Rs {fs['balance']:,.0f}", val_style),
         Paragraph(str(fs["status"]), val_style)],
    ], colWidths=[80, 95, 95, 105, 97])
    fee_t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(*LIGHT_BG)),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.Color(0.75, 0.85, 0.8)),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(fee_t)
    story.append(Spacer(1, 30))
    sig = Table([[Paragraph("Class Teacher: ______________________", val_style),
                  Paragraph("Principal: ______________________", val_style)]], colWidths=[235, 235])
    story.append(sig)
    doc.build(story, onFirstPage=lambda c, d: _footer(c, d, academy_name),
              onLaterPages=lambda c, d: _footer(c, d, academy_name))
    return buf.getvalue()

# ---------------- Class-wise student list ----------------
def class_list_pdf(academy_name, rows, class_name, month, session_label="", logo_bytes=None):
    """rows: list from db.class_student_list(). Returns PDF bytes (landscape A4)."""
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=28, rightMargin=28, topMargin=26, bottomMargin=32,
                            title=f"Class List - {class_name}")
    title_style = ParagraphStyle("rt", fontName="Helvetica-Bold", fontSize=14, leading=17,
                                 alignment=1, textColor=colors.Color(*NAVY))
    th = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=colors.white)
    td = ParagraphStyle("td", fontName="Helvetica", fontSize=8, leading=10, textColor=colors.Color(*NAVY))

    story = [_header_table(academy_name, f"Class Student List — {class_name} {session_label}".strip(), logo_bytes),
             Spacer(1, 6),
             Paragraph(f"{class_name} — Student List ({month})", title_style), Spacer(1, 6)]
    header = ["Sr.", "Student Name", "Father Name", "Board", "Phone / WhatsApp", "Monthly Fee",
              "Fee Status", "Balance", "Attendance %"]
    data = [[Paragraph(h, th) for h in header]]
    for i, r in enumerate(rows, start=1):
        data.append([
            Paragraph(str(i), td),
            Paragraph(str(r["name"]), td),
            Paragraph(str(r.get("father_name") or "-"), td),
            Paragraph(str(r.get("board") or "-"), td),
            Paragraph(str(r.get("phone") or "-"), td),
            Paragraph(f"Rs {float(r.get('monthly_fee') or 0):,.0f}", td),
            Paragraph(str(r["fee_status"]), td),
            Paragraph(f"Rs {float(r['fee_balance']):,.0f}", td),
            Paragraph(f"{r['attendance_pct']}% ({r['present_days']}/{r['total_days']})", td),
        ])
    if len(data) == 1:
        data.append([Paragraph("No students in this class.", td)] + [Paragraph("", td)] * 8)
    t = Table(data, colWidths=[28, 120, 110, 85, 105, 75, 70, 70, 95], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(*GREEN)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(*LIGHT_BG)]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.Color(0.75, 0.85, 0.8)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))
    total_balance = sum(float(r["fee_balance"]) for r in rows)
    story.append(Paragraph(f"Total students: <b>{len(rows)}</b> &nbsp;&nbsp; Total pending balance: <b>Rs {total_balance:,.0f}</b>",
                           ParagraphStyle("sm", fontName="Helvetica", fontSize=9.5, textColor=colors.Color(*NAVY))))
    doc.build(story, onFirstPage=lambda c, d: _footer(c, d, academy_name),
              onLaterPages=lambda c, d: _footer(c, d, academy_name))
    return buf.getvalue()
