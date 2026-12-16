import io
import re
from html import escape
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether

from src.config import DISCLAIMER


def report(result, title="", company=""):
    """Portable Unicode fonts come with Matplotlib."""
    fonts = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for name in ["DejaVuSans", "DejaVuSans-Bold"]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / (name + ".ttf"))))
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="JobShield AI screening report",
                            leftMargin=44, rightMargin=44, topMargin=52, bottomMargin=52)

    def para(text, size=10, color="#25334A", bold=False):
        style = ParagraphStyle("text", fontName="DejaVuSans-Bold" if bold else "DejaVuSans",
                               fontSize=size, leading=size*1.5, textColor=colors.HexColor(color),
                               spaceAfter=7)
        return Paragraph(escape(text), style)

    def page(canvas, document):
        canvas.setFillColor(colors.HexColor("#111827"))
        canvas.rect(0, A4[1]-36, A4[0], 36, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("DejaVuSans-Bold", 10)
        canvas.drawString(44, A4[1]-22, "JobShield AI   /   Scan Before You Apply.")
        canvas.drawRightString(A4[0]-44, A4[1]-22, str(document.page))

    def redact(value):
        return re.sub(r"\S+@\S+|(?:\d[\s-]*){7,}", "[redacted]", value)

    story = [para("OFFER REVIEW   /   " + result["date"], 9, "#475569", True),
             para(redact(title or "Job posting"), 20, bold=True),
             para(redact(company or "Employer unspecified")),
             para(result["headline"], 16, "#4338CA", True),
             para(f'{result["level"]} Risk · {result["score"]}/100 heuristic points' if result["score"] is not None
                  else result["level"] + " · No numeric score"),
             para("Employer unverified. Check the vacancy independently."),
             para("Model result — " + result["ml"] + " · " + result["version"]),
             Spacer(1, 9), para("Warning indicators", 13, bold=True)]
    if not result["flags"]:
        story.append(para("No configured warnings matched."))
    for flag in result["flags"]:
        # Exclude verbatim snippets that could contain contact or banking details.
        label = flag["name"]
        if result["score"] is not None:
            label += f'   +{flag["points"]}'
        story.append(KeepTogether([para(label, 11, "#4338CA", True),
                                   para(flag["explanation"])]))
    story.extend([para("Next steps", 13, bold=True),
                  *[para(f"{i}. {action}") for i, action in enumerate(result["actions"], 1)],
                  para(DISCLAIMER, 9, "#475569")])
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return buffer.getvalue()
