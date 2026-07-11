"""
db.py
SQLite-backed history of every match run, so users can see their score
improve over time as they tailor their resume.
"""

import sqlite3
import json
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "history.db")


def init_db():
    """Creates the database and table if they don't already exist.
    Safe to call every time the app starts."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS match_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            resume_label TEXT,
            jd_label TEXT,
            final_score REAL,
            semantic_score REAL,
            skill_overlap_score REAL,
            matched_skills TEXT,
            missing_skills TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_match(resume_label, jd_label, final_score, semantic_score,
              skill_overlap_score, matched_skills, missing_skills):
    """Inserts one match run into history. Skill lists are stored as JSON text."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO match_history
        (timestamp, resume_label, jd_label, final_score, semantic_score,
         skill_overlap_score, matched_skills, missing_skills)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(timespec="seconds"),
        resume_label,
        jd_label,
        final_score,
        semantic_score,
        skill_overlap_score,
        json.dumps(matched_skills),
        json.dumps(missing_skills),
    ))
    conn.commit()
    conn.close()


def get_all_history():
    """Returns all match history rows as a list of dicts, oldest first."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM match_history ORDER BY timestamp ASC")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    for row in rows:
        row["matched_skills"] = json.loads(row["matched_skills"])
        row["missing_skills"] = json.loads(row["missing_skills"])
    return rows


def clear_history():
    """Deletes all history rows. Used by a 'reset' button in the UI."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM match_history")
    conn.commit()
    conn.close()