from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUTPUTS = ROOT / "outputs"

FILES = [
    ("HLD_RAG_Customer_Support_Assistant.md", "HLD_RAG_Customer_Support_Assistant.pdf"),
    ("LLD_RAG_Customer_Support_Assistant.md", "LLD_RAG_Customer_Support_Assistant.pdf"),
    (
        "Technical_Documentation_RAG_Customer_Support_Assistant.md",
        "Technical_Documentation_RAG_Customer_Support_Assistant.pdf",
    ),
]


def clean_inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", text)


def build_styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "CustomTitle",
            parent=base["Title"],
            fontSize=22,
            leading=28,
            spaceAfter=18,
            textColor=colors.HexColor("#1f2937"),
        ),
        "h2": ParagraphStyle(
            "CustomH2",
            parent=base["Heading2"],
            fontSize=15,
            leading=19,
            spaceBefore=14,
            spaceAfter=8,
            textColor=colors.HexColor("#0f766e"),
        ),
        "h3": ParagraphStyle(
            "CustomH3",
            parent=base["Heading3"],
            fontSize=12,
            leading=15,
            spaceBefore=10,
            spaceAfter=5,
            textColor=colors.HexColor("#374151"),
        ),
        "body": ParagraphStyle(
            "CustomBody",
            parent=base["BodyText"],
            fontSize=10,
            leading=14,
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "CustomBullet",
            parent=base["BodyText"],
            fontSize=10,
            leading=14,
            leftIndent=18,
            firstLineIndent=-9,
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "CustomCode",
            parent=base["Code"],
            fontName="Courier",
            fontSize=8,
            leading=10,
            leftIndent=8,
            rightIndent=8,
            backColor=colors.HexColor("#f3f4f6"),
            borderColor=colors.HexColor("#d1d5db"),
            borderWidth=0.3,
            borderPadding=6,
            spaceBefore=6,
            spaceAfter=8,
        ),
    }


def markdown_to_story(markdown: str):
    styles = build_styles()
    story = []
    in_code = False
    code_lines: list[str] = []

    def flush_code():
        nonlocal code_lines
        if code_lines:
            story.append(Preformatted("\n".join(code_lines), styles["code"]))
            code_lines = []

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not line:
            story.append(Spacer(1, 0.06 * inch))
            continue

        if line.startswith("# "):
            story.append(Paragraph(clean_inline(line[2:]), styles["title"]))
        elif line.startswith("## "):
            story.append(Paragraph(clean_inline(line[3:]), styles["h2"]))
        elif line.startswith("### "):
            story.append(Paragraph(clean_inline(line[4:]), styles["h3"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + clean_inline(line[2:]), styles["bullet"]))
        elif re.match(r"^\d+\. ", line):
            story.append(Paragraph(clean_inline(line), styles["body"]))
        else:
            story.append(Paragraph(clean_inline(line), styles["body"]))

    flush_code()
    return story


def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawString(0.75 * inch, 0.45 * inch, "RAG-Based Customer Support Assistant")
    canvas.drawRightString(7.5 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(source: Path, target: Path):
    story = markdown_to_story(source.read_text(encoding="utf-8"))
    doc = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        rightMargin=0.72 * inch,
        leftMargin=0.72 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.72 * inch,
        title=source.stem.replace("_", " "),
    )
    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)


def main():
    OUTPUTS.mkdir(exist_ok=True)
    for md_name, pdf_name in FILES:
        build_pdf(DOCS / md_name, OUTPUTS / pdf_name)
        print(f"Generated {OUTPUTS / pdf_name}")


if __name__ == "__main__":
    main()

