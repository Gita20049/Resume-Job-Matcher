"""
skills.py
A simple, editable skills taxonomy + keyword-based skill extraction.
This is intentionally kept dependency-light (no spaCy) so beginners can run
it without installing large NLP models. You can expand SKILL_TAXONOMY freely.
"""

import re

# Feel free to add more skills/tools relevant to data science / your target roles.
SKILL_TAXONOMY = [
    "python", "sql", "r", "java", "c++",
    "pandas", "numpy", "scikit-learn", "sklearn", "xgboost", "lightgbm",
    "tensorflow", "pytorch", "keras",
    "power bi", "tableau", "dax", "power query", "excel",
    "matplotlib", "seaborn", "plotly",
    "faiss", "pinecone", "chromadb", "vector database", "embeddings",
    "gemini api", "openai", "llm", "rag", "langchain",
    "streamlit", "flask", "fastapi", "django",
    "aws", "s3", "glue", "athena", "quicksight", "ec2", "lambda",
    "azure", "gcp", "docker", "kubernetes",
    "git", "github", "ci/cd", "github actions",
    "machine learning", "deep learning", "nlp", "computer vision",
    "statistics", "a/b testing", "time series", "forecasting",
    "sqlite", "mysql", "postgresql", "mongodb", "duckdb",
    "reportlab", "sentence transformers", "hugging face", "spacy",
]


def extract_skills(text, taxonomy=None):
    """
    Returns the set of skills found in the given text.
    Case-insensitive, matches whole words/phrases.
    taxonomy: optional custom list of skills to check against. Defaults to
    the built-in SKILL_TAXONOMY if not provided.
    """
    if taxonomy is None:
        taxonomy = SKILL_TAXONOMY
    text_lower = text.lower()
    found = set()
    for skill in taxonomy:
        escaped = re.escape(skill)
        # For skills made only of letters/spaces (e.g. "python", "power bi"),
        # use \b word boundaries so short names like "r" don't match inside
        # other words (e.g. "your", "server").
        # For skills with symbols (e.g. "c++", "a/b testing"), boundaries
        # don't work the same way, so we fall back to a plain substring check.
        if re.fullmatch(r"[a-z0-9\s]+", skill):
            pattern = r"\b" + escaped.replace(r"\ ", r"\s+") + r"\b"
        else:
            pattern = escaped
        if re.search(pattern, text_lower):
            found.add(skill)
    return found


def skill_gap_analysis(resume_text, jd_text, taxonomy=None):
    """
    Compares skills found in resume vs skills found in job description.
    Returns a dict with matched, missing, and extra skills.
    taxonomy: optional custom skill list (see custom_skills.py to let users
    add their own skills through the UI).
    """
    resume_skills = extract_skills(resume_text, taxonomy)
    jd_skills = extract_skills(jd_text, taxonomy)

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills          # skills the JD wants, resume lacks
    extra = resume_skills - jd_skills             # skills resume has, JD doesn't ask for

    overlap_pct = (len(matched) / len(jd_skills) * 100) if jd_skills else 0.0

    return {
        "resume_skills": sorted(resume_skills),
        "jd_skills": sorted(jd_skills),
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing),
        "extra_skills": sorted(extra),
        "skill_overlap_percent": round(overlap_pct, 2),
    }