"""
batch_matcher.py
Handles three "advanced" matching modes on top of the core matcher.py logic:

1. batch_match_resume_to_jds  -> one resume vs many job descriptions, ranked
2. batch_match_jd_to_resumes  -> one job description vs many resumes, ranked
   (this is "recruiter mode")
3. compare_resume_versions    -> two resume versions vs one JD, side-by-side
"""

from matcher import compute_similarity
from skills import skill_gap_analysis
from score_breakdown import compute_full_breakdown


def _score_one_pair(resume_text, jd_text):
    """Runs the full scoring pipeline for a single resume/JD pair and
    returns a compact result dict. Reused by all batch functions below."""
    similarity_result = compute_similarity(resume_text, jd_text)
    gap_result = skill_gap_analysis(resume_text, jd_text)
    breakdown = compute_full_breakdown(
        similarity_result["overall_score_percent"],
        gap_result["skill_overlap_percent"],
        resume_text,
        jd_text,
    )
    return {
        "final_score": breakdown["final_score"],
        "semantic_score": similarity_result["overall_score_percent"],
        "skill_overlap_score": gap_result["skill_overlap_percent"],
        "matched_skills": gap_result["matched_skills"],
        "missing_skills": gap_result["missing_skills"],
        "breakdown": breakdown,
    }


def batch_match_resume_to_jds(resume_text, jd_list):
    """
    jd_list: list of dicts like [{"label": "Company A - Data Scientist", "text": "..."}]
    Returns the same list sorted by final_score descending, with scores added.
    """
    results = []
    for jd_item in jd_list:
        score_data = _score_one_pair(resume_text, jd_item["text"])
        results.append({
            "label": jd_item["label"],
            **score_data,
        })
    results.sort(key=lambda r: r["final_score"], reverse=True)
    return results


def batch_match_jd_to_resumes(jd_text, resume_list):
    """
    'Recruiter mode' - one JD against many candidate resumes.
    resume_list: list of dicts like [{"label": "Candidate_1.pdf", "text": "..."}]
    Returns the same list sorted by final_score descending.
    """
    results = []
    for resume_item in resume_list:
        score_data = _score_one_pair(resume_item["text"], jd_text)
        results.append({
            "label": resume_item["label"],
            **score_data,
        })
    results.sort(key=lambda r: r["final_score"], reverse=True)
    return results


def compare_resume_versions(resume_a_text, resume_a_label, resume_b_text, resume_b_label, jd_text):
    """
    Compares two resume versions against the same JD side-by-side.
    Returns both score dicts plus a simple verdict on which is stronger and why.
    """
    result_a = _score_one_pair(resume_a_text, jd_text)
    result_b = _score_one_pair(resume_b_text, jd_text)

    if result_a["final_score"] > result_b["final_score"]:
        winner = resume_a_label
    elif result_b["final_score"] > result_a["final_score"]:
        winner = resume_b_label
    else:
        winner = "Tie"

    # Skills present in the winner but not the other, as a quick "why" signal
    a_unique_matches = set(result_a["matched_skills"]) - set(result_b["matched_skills"])
    b_unique_matches = set(result_b["matched_skills"]) - set(result_a["matched_skills"])

    return {
        resume_a_label: result_a,
        resume_b_label: result_b,
        "winner": winner,
        "skills_only_in_a": sorted(a_unique_matches),
        "skills_only_in_b": sorted(b_unique_matches),
    }