"""Turn the decision note into a PDF."""
import unicodedata
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer


def clean(text):
    """Replace characters the built-in PDF font cannot draw."""
    for old, new in {"\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2014": "-", "₹": "Rs "}.items():
        text = text.replace(old, new)
    text = unicodedata.normalize("NFKC", text)
    return text.encode("cp1252", "replace").decode("cp1252")


def note_pdf(note, officer_decision):
    style = getSampleStyleSheet()
    story = [Image("assets/logo.png", 48, 48), Paragraph("Loan Decision Note", style["Title"]),
             Paragraph(f"<b>Officer's final decision: {officer_decision.upper()}</b>", style["Heading2"]),
             Spacer(1, 8)]
    story += [Paragraph(escape(clean(line)), style["Normal"]) if line.strip() else Spacer(1, 8)
              for line in note.split("\n")]
    buffer = BytesIO()
    SimpleDocTemplate(buffer).build(story)
    return buffer.getvalue()
