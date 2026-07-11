"""
custom_skills.py
Lets users add/remove their own skills from the Streamlit UI, persisted to a
JSON file (data/custom_skills.json) so it survives app restarts - no need to
edit skills.py by hand.
"""

import json
import os

CUSTOM_SKILLS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "custom_skills.json"
)


def load_custom_skills():
    """Returns the list of user-added custom skills, or an empty list if none yet."""
    if not os.path.exists(CUSTOM_SKILLS_PATH):
        return []
    with open(CUSTOM_SKILLS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_custom_skills(skills_list):
    os.makedirs(os.path.dirname(CUSTOM_SKILLS_PATH), exist_ok=True)
    with open(CUSTOM_SKILLS_PATH, "w", encoding="utf-8") as f:
        json.dump(sorted(set(skills_list)), f, indent=2)


def add_custom_skill(skill_name):
    skill_name = skill_name.strip().lower()
    if not skill_name:
        return load_custom_skills()
    current = load_custom_skills()
    if skill_name not in current:
        current.append(skill_name)
        save_custom_skills(current)
    return current


def remove_custom_skill(skill_name):
    skill_name = skill_name.strip().lower()
    current = load_custom_skills()
    if skill_name in current:
        current.remove(skill_name)
        save_custom_skills(current)
    return current


def get_full_taxonomy(base_taxonomy):
    """Merges the built-in SKILL_TAXONOMY (from skills.py) with any
    user-added custom skills, for use by extract_skills()."""
    return sorted(set(base_taxonomy) | set(load_custom_skills()))