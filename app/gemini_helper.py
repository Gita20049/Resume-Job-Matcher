"""
gemini_helper.py
Wraps calls to Google's Gemini API to generate:
1. A short gap-analysis explanation (why the match score is what it is)
2. Rewritten/tailored resume bullet point suggestions

If no API key is configured, functions return a friendly placeholder message
instead of crashing - this way the rest of the app still works while you're
setting up your API key.
"""

import os
from google import genai

_GEMINI_MODEL_NAME = "gemini-2.0-flash"
_client = None


def configure_gemini(api_key=None):
    """
    Configures the Gemini client. Call this once, e.g. at app startup.
    api_key: pass explicitly, OR set the GEMINI_API_KEY environment variable
    (recommended so you never hardcode/commit your key).
    """
    global _client
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        return False
    _client = genai.Client(api_key=key)
    return True


def _is_ready():
    return _client is not None


def generate_gap_summary(matched_skills, missing_skills, overall_score):
    """Asks Gemini for a short, encouraging, specific explanation of the match."""
    if not _is_ready():
        return ("[Gemini not configured] Add your API key to get an AI-generated "
                "explanation here. For now: you matched on "
                f"{len(matched_skills)} skills and are missing {len(missing_skills)}.")

    prompt = f"""
You are a career coach helping a student improve their resume for a job application.

Overall match score: {overall_score}%
Skills already matched: {', '.join(matched_skills) if matched_skills else 'none'}
Skills missing from resume: {', '.join(missing_skills) if missing_skills else 'none'}

In 3-4 concise sentences, explain how strong this match is, and suggest what to
prioritize learning or highlighting. Be specific and encouraging, not generic.
"""
    response = _client.models.generate_content(
        model=_GEMINI_MODEL_NAME,
        contents=prompt,
    )
    return response.text.strip()


def suggest_resume_bullets(resume_text, jd_text, missing_skills):
    """Asks Gemini to suggest 3 tailored resume bullet points."""
    if not _is_ready():
        return ("[Gemini not configured] Add your API key to get tailored bullet "
                "point suggestions here.")

    prompt = f"""
Here is a candidate's resume text:
---
{resume_text[:3000]}
---

Here is a job description they are applying to:
---
{jd_text[:2000]}
---

The candidate's resume is missing these skills/keywords the job wants:
{', '.join(missing_skills) if missing_skills else 'none'}

Suggest 3 new or rewritten resume bullet points that would help this resume
better match the job description. Only suggest things that are a reasonable,
honest extension of the candidate's existing experience - do not invent
skills or experience they clearly don't have. Format as a plain numbered list.
"""
    response = _client.models.generate_content(
        model=_GEMINI_MODEL_NAME,
        contents=prompt,
    )
    return response.text.strip()