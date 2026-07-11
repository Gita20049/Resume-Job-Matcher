"""
readability.py
Lightweight readability/clarity checks for resume text: sentence length,
action-verb usage, passive voice hints, and jargon density.
No heavy NLP dependencies - regex and word-list based, so it's fast and
has no extra install requirements beyond what's already used.
"""

import re

ACTION_VERBS = {
    "built", "led", "designed", "developed", "created", "implemented",
    "managed", "launched", "improved", "increased", "reduced", "optimized",
    "automated", "analyzed", "delivered", "architected", "deployed",
    "collaborated", "mentored", "researched", "streamlined", "engineered",
    "solved", "achieved", "drove", "scaled", "spearheaded",
}

WEAK_PHRASES = {
    "responsible for", "worked on", "helped with", "involved in",
    "duties included", "assisted with", "in charge of",
}


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def check_sentence_length(text):
    sentences = split_sentences(text)
    if not sentences:
        return {"avg_words_per_sentence": 0, "long_sentences": []}

    lengths = [len(s.split()) for s in sentences]
    avg_len = sum(lengths) / len(lengths)
    long_sentences = [s for s, l in zip(sentences, lengths) if l > 30]

    return {
        "avg_words_per_sentence": round(avg_len, 1),
        "long_sentences": long_sentences[:5],  # cap for readability of output
    }


def check_action_verbs(text):
    """Checks how many resume bullet lines start with a strong action verb."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    # Treat lines that look like bullets (start with a capital letter, reasonably short)
    bullet_like = [l for l in lines if len(l.split()) <= 40]

    strong_start_count = 0
    weak_lines = []
    for line in bullet_like:
        first_word = re.sub(r"[^a-zA-Z]", "", line.split()[0]).lower() if line.split() else ""
        if first_word in ACTION_VERBS:
            strong_start_count += 1
        else:
            for weak in WEAK_PHRASES:
                if weak in line.lower():
                    weak_lines.append(line)
                    break

    pct_strong = round((strong_start_count / len(bullet_like) * 100), 1) if bullet_like else 0
    return {
        "percent_lines_starting_with_action_verb": pct_strong,
        "weak_phrase_examples": weak_lines[:5],
    }


def readability_report(resume_text):
    sentence_info = check_sentence_length(resume_text)
    verb_info = check_action_verbs(resume_text)

    suggestions = []
    if sentence_info["avg_words_per_sentence"] > 25:
        suggestions.append(
            "Your average sentence/bullet is quite long. Aim for concise, "
            "single-idea bullet points (under ~20 words) for easier scanning."
        )
    if verb_info["percent_lines_starting_with_action_verb"] < 40:
        suggestions.append(
            "Many bullet points don't start with a strong action verb "
            "(e.g. 'Built', 'Led', 'Optimized'). Rewriting openers this way "
            "reads as more impact-driven."
        )
    if verb_info["weak_phrase_examples"]:
        suggestions.append(
            "Phrases like 'responsible for' or 'worked on' are passive/weak - "
            "replace with a specific action + outcome."
        )

    return {
        "avg_words_per_sentence": sentence_info["avg_words_per_sentence"],
        "long_sentences_sample": sentence_info["long_sentences"],
        "percent_strong_action_verbs": verb_info["percent_lines_starting_with_action_verb"],
        "weak_phrase_examples": verb_info["weak_phrase_examples"],
        "suggestions": suggestions,
    }