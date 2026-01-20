import os
from typing import Dict, List
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def safe_paragraph_text(text):
    text = escape(text)
    text = text.replace("&lt;br/&gt;", "<br/>")
    return text


def _to_br(text: str) -> str:
    return (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")


def export_mcqs_to_pdf(mcqs: List[dict], output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    story = []

    story.append(Paragraph(safe_paragraph_text("MCQ Generator Output"), styles["Title"]))
    story.append(Spacer(1, 12))

    for i, mcq in enumerate(mcqs or [], start=1):
        q = mcq.get("question", "")
        options = mcq.get("options", {}) or {}
        correct = mcq.get("correct_answer", "")

        story.append(Paragraph(safe_paragraph_text(_to_br(f"{i}. {q}")), styles["Normal"]))
        story.append(Spacer(1, 6))

        opt_lines = []
        for key in ["A", "B", "C", "D"]:
            if key in options:
                opt_lines.append(f"{key}. {options[key]}")
        if opt_lines:
            story.append(Paragraph(safe_paragraph_text(_to_br("<br/>".join(opt_lines))), styles["Normal"]))
            story.append(Spacer(1, 6))

        if correct:
            story.append(Paragraph(safe_paragraph_text(_to_br(f"Answer: {correct}")), styles["Normal"]))
            story.append(Spacer(1, 10))
        else:
            story.append(Spacer(1, 10))

    if len(story) <= 2:
        story.append(Paragraph(safe_paragraph_text("No MCQs were generated."), styles["Normal"]))

    doc.build(story)
    return output_path


def export_units_to_pdf(units_dict: Dict, output_path: str) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    story = []

    story.append(Paragraph(safe_paragraph_text("MCQ Generator Output (Unit-wise)"), styles["Title"]))
    story.append(Spacer(1, 12))

    for unit_name, mcqs in (units_dict or {}).items():
        story.append(Paragraph(safe_paragraph_text(_to_br(str(unit_name))), styles["Heading2"]))
        story.append(Spacer(1, 10))

        for i, mcq in enumerate(mcqs or [], start=1):
            q = mcq.get("question", "")
            options = mcq.get("options", {}) or {}
            correct = mcq.get("correct_answer", "")

            story.append(Paragraph(safe_paragraph_text(_to_br(f"{i}. {q}")), styles["Normal"]))
            story.append(Spacer(1, 6))

            opt_lines = []
            for key in ["A", "B", "C", "D"]:
                if key in options:
                    opt_lines.append(f"{key}. {options[key]}")
            if opt_lines:
                story.append(Paragraph(safe_paragraph_text(_to_br("<br/>".join(opt_lines))), styles["Normal"]))
                story.append(Spacer(1, 6))

            if correct:
                story.append(Paragraph(safe_paragraph_text(_to_br(f"Answer: {correct}")), styles["Normal"]))
                story.append(Spacer(1, 10))
            else:
                story.append(Spacer(1, 10))

        story.append(Spacer(1, 12))

    if len(story) <= 2:
        story.append(Paragraph(safe_paragraph_text("No unit MCQs were generated."), styles["Normal"]))

    doc.build(story)
    return output_path

