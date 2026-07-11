"""
pdf_report.py
Generates a polished, downloadable PDF "Match Report" summarizing the
resume-vs-JD analysis: scores, matched/missing skills, and AI suggestions.
"""

from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from datetime import datetime


def _skills_to_paragraphs(skills, style):
    if not skills:
        return [Paragraph("None", style)]
    return [Paragraph(", ".join(skills), style)]


def generate_match_report_pdf(output_path, resume_label, jd_label, breakdown,
                                matched_skills, missing_skills, ats_result=None,
                                readability_result=None, ai_summary=None,
                                ai_bullets=None):
    """
    Builds a multi-section PDF report and writes it to output_path.
    breakdown: dict from score_breakdown.compute_full_breakdown()
    ats_result: dict from ats_checker.run_ats_check() (optional)
    readability_result: dict from readability.readability_report() (optional)
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter,
                             topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    heading_style = styles["Heading1"]
    subheading_style = styles["Heading2"]
    body_style = styles["Normal"]
    small_style = ParagraphStyle("small", parent=body_style, fontSize=9, textColor=colors.grey)

    story = []

    # --- Title ---
    story.append(Paragraph("Resume-to-Job Match Report", heading_style))
    story.append(Paragraph(
        f"Resume: {resume_label} &nbsp;|&nbsp; Job: {jd_label}", body_style
    ))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", small_style
    ))
    story.append(Spacer(1, 16))

    # --- Overall score ---
    story.append(Paragraph(f"Overall Match Score: {breakdown['final_score']}%", subheading_style))
    story.append(Spacer(1, 8))

    # --- Score breakdown table ---
    table_data = [["Component", "Score", "Weight", "Notes"]]
    for key, comp in breakdown["components"].items():
        table_data.append([
            key.replace("_", " ").title(),
            f"{comp['score']}%",
            f"{int(comp['weight'] * 100)}%",
            comp["label"],
        ])
    score_table = Table(table_data, colWidths=[1.3 * inch, 0.7 * inch, 0.7 * inch, 2.8 * inch])
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 16))

    # --- Matched / missing skills ---
    story.append(Paragraph("Matched Skills", subheading_style))
    story.extend(_skills_to_paragraphs(matched_skills, body_style))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Missing Skills", subheading_style))
    story.extend(_skills_to_paragraphs(missing_skills, body_style))
    story.append(Spacer(1, 16))

    # --- ATS check section (optional) ---
    if ats_result:
        story.append(Paragraph(f"ATS Compatibility Score: {ats_result['ats_score']}%", subheading_style))
        if ats_result["issues"]:
            items = [ListItem(Paragraph(issue, body_style)) for issue in ats_result["issues"]]
            story.append(ListFlowable(items, bulletType="bullet"))
        else:
            story.append(Paragraph("No major ATS issues detected.", body_style))
        story.append(Spacer(1, 16))

    # --- Readability section (optional) ---
    if readability_result:
        story.append(Paragraph("Readability & Clarity", subheading_style))
        story.append(Paragraph(
            f"Avg words per bullet/sentence: {readability_result['avg_words_per_sentence']} | "
            f"Bullets starting with strong action verbs: "
            f"{readability_result['percent_strong_action_verbs']}%",
            body_style
        ))
        if readability_result["suggestions"]:
            items = [ListItem(Paragraph(s, body_style)) for s in readability_result["suggestions"]]
            story.append(ListFlowable(items, bulletType="bullet"))
        story.append(Spacer(1, 16))

    # --- AI summary (optional) ---
    if ai_summary:
        story.append(Paragraph("AI Gap Analysis", subheading_style))
        story.append(Paragraph(ai_summary, body_style))
        story.append(Spacer(1, 12))

    if ai_bullets:
        story.append(Paragraph("Suggested Resume Bullet Points", subheading_style))
        story.append(Paragraph(ai_bullets.replace("\n", "<br/>"), body_style))

    doc.build(story)
    return output_path