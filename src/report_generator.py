"""Generate a PDF in memory from exactly the analysis shown on screen."""
from html import escape
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .resume_parser import CORE, SECTIONS
from .scoring import Analysis

NAVY = "#14213B"
INDIGO = "#5046CE"
BODY = "#33435F"
MUTED = "#526582"
GREEN = "#007358"
AMBER = "#984A0B"
WIDTH = A4[0] - 100


def _p(text, size=10, color=BODY, bold=False, *, after=0, before=0, keep=False, align=0):
    style = ParagraphStyle(
        "report", fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size, textColor=HexColor(color), leading=size * 1.38, alignment=align,
        spaceBefore=before, spaceAfter=after, keepWithNext=keep,
    )
    return Paragraph(escape(str(text)), style)


def _title(text):
    return _p(text, 15, NAVY, True, before=14, after=7, keep=True)


def _items(values):
    return ", ".join(values) or "None"


def _header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(HexColor(INDIGO))
    canvas.roundRect(50, 784, 20, 20, 5, fill=1, stroke=0)
    canvas.setStrokeColor(HexColor("#FFFFFF"))
    canvas.setLineWidth(1.5)
    canvas.circle(59, 795, 4)
    canvas.line(62, 792, 65, 789)
    canvas.setFillColor(HexColor(NAVY))
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(77, 789, "ResumeLens")
    canvas.setFillColor(HexColor(MUTED))
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(545, 790, doc.analysis_date)
    canvas.setStrokeColor(HexColor("#DBE1ED"))
    canvas.setLineWidth(0.7)
    canvas.line(50, 769, 545, 769)
    canvas.line(50, 59, 545, 59)
    canvas.drawString(50, 40, "Document overlap only. This score cannot predict hiring outcomes.")
    canvas.drawRightString(545, 40, f"Page {doc.page}")
    canvas.restoreState()


def _table(rows, widths):
    table = Table(rows, colWidths=widths, hAlign="LEFT", repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor(NAVY)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#F1F4FA"), HexColor("#FAFBFE")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return table


def _breakdown(result):
    rows = [[_p(h, 9, "#FFFFFF", True, align=TA_RIGHT if i else 0)
             for i, h in enumerate(("Component", "Base weight", "Coverage", "Points"))]]
    for part in result.components:
        values = (f"{part.weight}%", f"{part.score:.2f}%" if part.score is not None else "N/A",
                  f"{part.points:.2f}" if part.points is not None else "Excluded")
        rows.append([_p(part.name)] + [_p(v, 10, BODY, align=TA_RIGHT) for v in values])
    return _table(rows, [WIDTH - 270, 90, 90, 90])


def generate_report(result: Analysis) -> bytes:
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, title="ResumeLens | Match report",
                            author="ResumeLens", leftMargin=44, rightMargin=44, topMargin=85, bottomMargin=68)
    doc.analysis_date = result.created.strftime("%d %B %Y")
    story = [
        _p("Resume match report", 23, NAVY, True, after=10),
        _p(f"{result.score:.2f} / 100", 30, INDIGO, True),
        _p(result.label, 13, NAVY, True, after=4),
        _p(f"{len(result.matched)} skills matched   /   {len(result.missing)} not found   /   "
           f"{len(result.keywords['matched'])} keywords matched", 10, MUTED),
        _title("Score breakdown"), _breakdown(result), Spacer(1, 7),
        _p(f"Points = coverage percentage x base weight / {result.available_weight}. "
           "Unavailable components are excluded. The total uses unrounded points.", 9, MUTED),
        _title("Skill comparison"),
    ]
    for label, group in (("Required", result.required), ("Preferred", result.preferred)):
        story.append(_p(label, 11, NAVY, True, before=5, after=3, keep=True))
        if group["score"] is None:
            story.append(_p("No skills assigned to this group.", 10, MUTED))
        else:
            story.extend([_p("Matched  /  " + _items(group["matched"]), 10, GREEN),
                          _p("Not found  /  " + _items(group["missing"]), 10, AMBER)])
    story.append(_p("Additional resume skills  /  " + _items(result.additional), before=7))
    if result.job["unclear"]:
        story.append(_p("Unclassified in posting  /  " + _items(result.job["unclear"]), before=4))
    story.extend([
        _title("Role keywords"),
        _p("Matched  /  " + _items(result.keywords["matched"]), 10, GREEN),
        _p("Not found  /  " + _items(result.keywords["missing"]), 10, AMBER, after=7),
        _p("A missing term means no matching wording was found in the reviewed text.", 9, MUTED),
        PageBreak(), _p("Revision plan", 23, NAVY, True, after=10),
    ])
    for index, (heading, body) in enumerate(result.tips, 1):
        story.extend([_p(f"{index}.  {heading}", 11, INDIGO, True, after=2, before=7, keep=True), _p(body)])
    health = result.health
    pages = str(result.pages) if result.pages else "Unavailable for this format"
    story.extend([
        _title("Resume health"),
        _p(f"Words  /  {health['words']}      Pages  /  {pages}", after=6),
        _p("Detected or confirmed  /  " + _items(health["sections"]), 10, GREEN, after=4),
        _p("Core sections to check  /  " + _items([s for s in CORE if s not in health["sections"]]), 10, AMBER, after=4),
        _p("Optional sections to check  /  " + _items([s for s in SECTIONS if s not in CORE and s not in health["sections"]]), after=4),
        _p("Action verbs  /  " + _items(health["verbs"]), after=4),
        _p("Repeated terms  /  " + _items([f"{w} ({n})" for w, n in health["repeated"].items()]), after=4),
    ])
    for warning in result.warnings:
        story.append(_p(warning, 10, AMBER))
    if result.job["manual"]:
        story.append(_title("Review these qualifications manually"))
        story.extend(_p(t, 10, BODY, after=4) for t in result.job["manual"])
    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return stream.getvalue()
