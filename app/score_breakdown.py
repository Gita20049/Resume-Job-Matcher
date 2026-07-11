"""
score_breakdown.py
Combines semantic similarity + skill overlap + experience-level signals into
one explainable score, instead of a single opaque number.
"""

EXPERIENCE_KEYWORDS = {
    "entry": ["entry level", "entry-level", "fresher", "0-1 years", "junior",
              "graduate", "new grad", "intern"],
    "mid": ["2-4 years", "3-5 years", "mid level", "mid-level", "associate"],
    "senior": ["senior", "5+ years", "lead", "principal", "staff", "7+ years",
               "10+ years", "manager", "head of"],
}


def detect_experience_level(text):
    """Very lightweight heuristic - looks for common phrases indicating
    seniority level. Returns 'entry', 'mid', 'senior', or 'unknown'."""
    text_lower = text.lower()
    for level, keywords in EXPERIENCE_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                return level
    return "unknown"


def experience_match_score(resume_text, jd_text):
    """
    Returns a 0-100 score for how well the candidate's apparent experience
    level matches what the JD is asking for. If either side is 'unknown',
    we return a neutral 70 (don't penalize when we can't tell).
    """
    resume_level = detect_experience_level(resume_text)
    jd_level = detect_experience_level(jd_text)

    if resume_level == "unknown" or jd_level == "unknown":
        return 70.0, resume_level, jd_level

    if resume_level == jd_level:
        return 100.0, resume_level, jd_level

    # Adjacent levels (e.g. entry applying to mid) get partial credit
    order = ["entry", "mid", "senior"]
    distance = abs(order.index(resume_level) - order.index(jd_level))
    if distance == 1:
        return 55.0, resume_level, jd_level
    return 25.0, resume_level, jd_level


def compute_full_breakdown(semantic_score, skill_overlap_score, resume_text, jd_text,
                            weights=None):
    """
    Combines all sub-scores into one weighted final score.
    weights: dict with keys 'semantic', 'skills', 'experience' summing to 1.0
    """
    if weights is None:
        weights = {"semantic": 0.5, "skills": 0.35, "experience": 0.15}

    exp_score, resume_level, jd_level = experience_match_score(resume_text, jd_text)

    final_score = (
        semantic_score * weights["semantic"]
        + skill_overlap_score * weights["skills"]
        + exp_score * weights["experience"]
    )

    return {
        "final_score": round(final_score, 2),
        "components": {
            "semantic_similarity": {
                "score": round(semantic_score, 2),
                "weight": weights["semantic"],
                "label": "How similar the overall wording/context is",
            },
            "skill_overlap": {
                "score": round(skill_overlap_score, 2),
                "weight": weights["skills"],
                "label": "% of JD's required skills found in resume",
            },
            "experience_level": {
                "score": round(exp_score, 2),
                "weight": weights["experience"],
                "label": f"Resume looks like: {resume_level} | JD wants: {jd_level}",
            },
        },
    }