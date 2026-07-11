"""
ats_checker.py
Heuristic checks for common ATS (Applicant Tracking System) parsing problems.
This does NOT parse the actual PDF layout (that needs the raw file) - it
works off extracted text and flags patterns that usually indicate trouble.
"""

import re


def check_contact_info(text):
    """Checks for presence of email and phone number - ATS systems and
    recruiters both need these to be machine-readable."""
    issues = []
    has_email = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text))
    has_phone = bool(re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}", text))

    if not has_email:
        issues.append("No email address detected - make sure it's in plain text, not an image/icon.")
    if not has_phone:
        issues.append("No phone number detected - make sure it's in plain text, not an image/icon.")
    return issues, has_email, has_phone


def check_standard_sections(text):
    """Checks for standard section headers ATS parsers look for."""
    text_lower = text.lower()
    expected_sections = {
        "experience": ["experience", "work experience", "employment history"],
        "education": ["education", "academic background"],
        "skills": ["skills", "technical skills", "core competencies"],
    }
    missing = []
    for section, variants in expected_sections.items():
        if not any(v in text_lower for v in variants):
            missing.append(section)
    return missing


def check_formatting_red_flags(raw_text):
    """
    Looks for signs the original document used tables/columns/graphics that
    often garble when parsed by ATS software. Since we only have extracted
    text, we look at telltale symptoms: lots of very short lines close
    together (columns collapsing into fragments) or unusual character noise.
    """
    issues = []
    lines = [l for l in raw_text.splitlines() if l.strip()]

    if not lines:
        return ["No readable text extracted at all - the file may be a scanned image."]

    short_lines = [l for l in lines if len(l.strip()) <= 3]
    short_line_ratio = len(short_lines) / len(lines)
    if short_line_ratio > 0.25:
        issues.append(
            "Many very short/fragmented lines detected - this often happens when a "
            "resume uses multi-column layouts or tables, which can scramble text order "
            "in ATS systems. Consider a single-column layout."
        )

    weird_chars = len(re.findall(r"[^\x00-\x7F]", raw_text))
    if weird_chars > 20:
        issues.append(
            "Several unusual/non-standard characters detected - check for special "
            "bullet symbols, icons, or non-standard fonts that may not parse cleanly."
        )

    return issues


def check_keyword_density(resume_text, jd_skills_found, jd_skills_total):
    """Flags if keyword usage looks too sparse or suspiciously stuffed."""
    issues = []
    if jd_skills_total == 0:
        return issues

    ratio = jd_skills_found / jd_skills_total
    if ratio < 0.25:
        issues.append(
            "Very few of the job description's key skills appear in your resume "
            "text. Even if you have the skill, ATS systems match on literal keywords - "
            "make sure important tools/skills are spelled out explicitly."
        )

    # crude stuffing check: same skill word repeated excessively
    words = resume_text.lower().split()
    if len(words) > 0:
        from collections import Counter
        counts = Counter(words)
        most_common_word, most_common_count = counts.most_common(1)[0]
        if most_common_count / len(words) > 0.08 and len(most_common_word) > 3:
            issues.append(
                f"The word '{most_common_word}' appears unusually often - avoid keyword "
                "stuffing, as some ATS systems and most recruiters penalize it."
            )
    return issues


def run_ats_check(raw_resume_text, resume_skills_found_count, jd_skills_total_count):
    """
    Runs all ATS checks and returns a consolidated report with a pass/warn
    status per check and an overall score out of 100.
    """
    contact_issues, has_email, has_phone = check_contact_info(raw_resume_text)
    missing_sections = check_standard_sections(raw_resume_text)
    formatting_issues = check_formatting_red_flags(raw_resume_text)
    keyword_issues = check_keyword_density(
        raw_resume_text, resume_skills_found_count, jd_skills_total_count
    )

    all_issues = contact_issues + formatting_issues + keyword_issues
    if missing_sections:
        all_issues.append(
            f"Missing standard section header(s): {', '.join(missing_sections)}. "
            "Use clear headers like 'Experience', 'Education', 'Skills'."
        )

    # Simple scoring: start at 100, deduct per issue category, floor at 0
    penalty_per_issue = 12
    score = max(0, 100 - penalty_per_issue * len(all_issues))

    return {
        "ats_score": score,
        "has_email": has_email,
        "has_phone": has_phone,
        "missing_sections": missing_sections,
        "issues": all_issues,
        "total_issues": len(all_issues),
    }