import io
import re
from threading import Lock
from html import escape
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Table, TableStyle, SimpleDocTemplate, Paragraph, Spacer, KeepTogether

from src.config import DISCLAIMER


_font_lock = Lock()


def report(result, title="", company=""):
    with _font_lock:
        return _build(result, title, company)


def _build(result, title, company):
    """Portable Unicode fonts come with Matplotlib."""
    fonts = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for name in ["DejaVuSans", "DejaVuSans-Bold"]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / (name + ".ttf"))))
    devanagari = next(
        (
            x
            for x in (
                Path("C:/Windows/Fonts/Nirmala.ttf"),
                Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
            )
            if x.is_file()
        ),
        None,
    )
    if devanagari:
        pdfmetrics.registerFont(TTFont("Hindi", str(devanagari)))
    fields = result.get("fields", {})
    title = title or fields.get("title", "")
    company = company or fields.get("company", "")
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="JobShield AI screening report",
        leftMargin=44,
        rightMargin=44,
        topMargin=52,
        bottomMargin=52,
    )

    def para(text, size=10, color="#25334A", bold=False):
        style = ParagraphStyle(
            "text",
            fontName="DejaVuSans-Bold" if bold else "DejaVuSans",
            fontSize=size,
            leading=size * 1.5,
            textColor=colors.HexColor(color),
            spaceAfter=7,
        )
        safe = escape(re.sub(r"[\x00-\x08\x0b-\x1f]", " ", text))
        if devanagari:
            safe = re.sub(r"[\u0900-\u097f]+", r'<font name="Hindi">\g<0></font>', safe)
        return Paragraph(safe, style)

    def page(canvas, document):
        canvas.setFillColor(colors.HexColor("#111827"))
        canvas.rect(0, A4[1] - 36, A4[0], 36, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("DejaVuSans-Bold", 10)
        canvas.drawString(44, A4[1] - 22, "JobShield AI   /   Scan Before You Apply.")
        canvas.drawRightString(A4[0] - 44, A4[1] - 22, str(document.page))

    def redact(value):
        for key in ("candidate", "hr", "phone", "address", "reference"):
            if len(fields.get(key, "")) > 2:
                value = re.sub(re.escape(fields[key]), "[redacted]", value, flags=re.I)
        value = re.sub(
            r"(?i)\b(password|otp|cvv|pin|passcode)\s*(?:is\b|:|=)\s*\S+", r"\1 [redacted]", value
        )
        return re.sub(
            r"(?i)[^\s@]{1,90}@[^\s@]+|https?://\S+|(?:\d[ -]*){7,}|\b[A-Z]{5}\d{4}[A-Z]\b|\b(?:otp|pin|password|cvv)\s*(?:is|:|=)?\s*\d{3,6}\b",
            "[redacted]",
            value,
        )

    pay = []
    if result["pay_rows"]:
        rows = [[para(t, 9, "#FFFFFF", True) for t in ("Component", "Monthly / quoted", "Annual")]]
        rows += [[para(redact(x or "–"), 9) for x in row] for row in result["pay_rows"]]
        pay = [
            Table(
                rows,
                colWidths=[150, 164, 168],
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243954")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EFF4FA"), colors.white]),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]
                ),
            ),
            Spacer(1, 8),
        ]
    ref = fields.get("reference", "")
    story = [
        para("OFFER REVIEW   /   " + result["date"], 9, "#475569", True),
        para(
            "Report " + result["id"] + "   ·   " + redact(result["document"].get("name", "Pasted text"))
        ),
        para(
            result["kind"]
            + "   /   Joining · "
            + redact(fields.get("joining") or "Unknown")
            + "   /   Reference · "
            + ("…" + ref[-4:] if len(ref) > 6 else "Withheld" if ref else "Unknown")
        ),
        para(redact(title or "Job posting"), 20, bold=True),
        para(redact(company or "Employer unspecified")),
        para(result["headline"], 16, "#4338CA", True),
        para(
            f'{result["band"]} Risk · {result["score"]}/100 heuristic points'
            if result["score"] is not None
            else result["level"] + " · No numeric score"
        ),
        para(result["summary"], 10, "#324688", True),
        para("Content risk · " + result["content"] + "   /   Extraction · " + result["quality"]),
        para("Employer · " + result["employer"]["display"] + ". Offer issuance unverified."),
        para("Registry record · " + result["employer"]["registry"] + "   /   Recruiter unverified"),
        para("Salary · " + result["salary"]["status"], 11, bold=True),
        *pay,
        *[
            para(redact(note))
            for note in result["salary"]["checks"]
            + result["salary"]["conflicts"]
            + result["salary"]["notes"]
            + result["checks"]["conflicts"]
            + result["checks"]["notes"]
        ],
        para(result["document"].get("signature", "No digital signature verified.")),
        para(
            "Rule points "
            + str(sum(f["points"] for f in result["flags"]))
            + " · ML points "
            + str(result["bonus"])
            + " · Capped at 100"
            if result["score"] is not None
            else "Points withheld"
        ),
        para("Model result — " + result["ml"] + " · " + result["version"]),
        Spacer(1, 9),
    ]
    heading = para("Warning indicators", 13, bold=True)
    if not result["flags"]:
        story.append(heading)
        story.append(para("No configured warnings matched."))
    for index, flag in enumerate(result["flags"]):
        label = flag["name"] + " · " + flag["impact"] + " · " + flag["quality"]
        if flag.get("page"):
            label += " · Page " + str(flag["page"])
        if result["score"] is not None:
            label += f'   +{flag["points"]}'
        block = [para(label, 11, "#4338CA", True), para(redact(flag["explanation"]))]
        if flag["sentence"]:
            quote = redact(flag["sentence"])
            if flag["key"] == "identity" and "@" in flag["sentence"]:
                quote += " · Domain " + redact(result["employer"]["domain"])
            block.append(para(quote, 9))
        block.append(para(flag["action"], 9, "#334155"))
        if index == 0:
            block.insert(0, heading)
        story.append(KeepTogether(block))
    if result["positives"]:
        story.append(para("Reassuring wording · verify independently", 12, "#116149", True))
        for statement in result["positives"][:12]:
            item = next(p for p in result["payments"] if p["sentence"] == statement)
            story.append(
                para(
                    (f"Page {item['page']} · " if item["page"] else "") + "+0 · " + redact(statement),
                    10,
                    "#116149",
                )
            )
    story.append(
        para(
            "Limitations · OCR and language rules can miss context. Points are not probabilities. Offline checks cannot confirm hiring authority.",
            9,
        )
    )
    story.extend(
        [
            para("Next steps", 13, bold=True),
            *[para(f"{i}. {action}") for i, action in enumerate(result["actions"], 1)],
            para(DISCLAIMER, 9, "#475569"),
        ]
    )
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return buffer.getvalue()
