"""
app.py
Resume-to-Job Matching System — Advanced Edition.

Tabs:
1. Single Match      - the original one resume vs one JD flow, now with
                        score breakdown, ATS check, readability check, PDF export
2. Batch Match        - one resume vs many JDs, ranked
3. Recruiter Mode      - one JD vs many resumes, ranked
4. Compare Versions   - two resume versions vs one JD, side-by-side
5. History            - SQLite-backed score history over time
6. Custom Skills      - add/remove skills from the taxonomy via the UI

Run with:
    streamlit run app/app.py
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import os

from extractor import extract_text, clean_text
from skills import SKILL_TAXONOMY, skill_gap_analysis
from matcher import compute_similarity
from gemini_helper import configure_gemini, generate_gap_summary, suggest_resume_bullets
from score_breakdown import compute_full_breakdown
from ats_checker import run_ats_check
from readability import readability_report
from pdf_report import generate_match_report_pdf
from batch_matcher import batch_match_resume_to_jds, batch_match_jd_to_resumes, compare_resume_versions
from db import init_db, log_match, get_all_history, clear_history
from custom_skills import add_custom_skill, remove_custom_skill, load_custom_skills, get_full_taxonomy

from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="Resume-to-Job Matcher — Advanced", page_icon="📄", layout="wide")
init_db()

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

st.sidebar.title("⚙️ Setup")
if configure_gemini():
    st.sidebar.success("Gemini configured✅")
else:
    st.sidebar.warning("Gemini API key not found in .env")

st.session_state.dark_mode = st.sidebar.toggle("🌙 Dark mode", value=st.session_state.dark_mode)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Tip: use the tabs above to switch between single match, batch matching, "
    "recruiter mode, version comparison, and your score history."
)

if st.session_state.dark_mode:
    st.markdown("""
        <style>
        .stApp { background-color: #0e1117; color: #fafafa; }
        </style>
    """, unsafe_allow_html=True)

st.title("📄 Resume-to-Job Matching System")
st.caption("Advanced edition: batch matching, ATS checks, readability scoring, and more.")

tabs = st.tabs([
    "🔍 Single Match", "📚 Batch Match", "🧑‍💼 Recruiter Mode",
    "⚖️ Compare Versions", "📈 History", "🏷️ Custom Skills"
])

full_taxonomy = get_full_taxonomy(SKILL_TAXONOMY)


def _resolve_text(uploaded_file, manual_text):
    if uploaded_file is not None:
        return clean_text(extract_text(uploaded_file, uploaded_file.name))
    if manual_text.strip():
        return clean_text(manual_text)
    return None


def _radar_chart(jd_skills, matched_skills):
    if not jd_skills:
        st.info("No known skills detected in the job description to chart.")
        return
    values = [1 if s in matched_skills else 0 for s in jd_skills]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values + [values[0]], theta=jd_skills + [jd_skills[0]],
        fill='toself', name='Matched',
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 1], tickvals=[0, 1])),
        showlegend=False, height=420,
    )
    st.plotly_chart(fig, use_container_width=True)


# =========================================================
# TAB 1: SINGLE MATCH
# =========================================================
with tabs[0]:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Your Resume")
        resume_file = st.file_uploader("Upload resume", type=["pdf", "docx", "txt"], key="s_resume")
        resume_manual = st.text_area("...or paste resume text", height=140, key="s_resume_manual")
        resume_label = st.text_input("Label this resume (for history)", value="My Resume", key="s_resume_label")
    with col2:
        st.subheader("Job Description")
        jd_file = st.file_uploader("Upload job description", type=["pdf", "docx", "txt"], key="s_jd")
        jd_manual = st.text_area("...or paste job description", height=140, key="s_jd_manual")
        jd_label = st.text_input("Label this JD (for history)", value="Target Job", key="s_jd_label")

    if st.button("🔍 Analyze Match", type="primary", key="s_run"):
        resume_text = _resolve_text(resume_file, resume_manual)
        jd_text = _resolve_text(jd_file, jd_manual)

        if not resume_text:
            st.error("Please upload or paste a resume.")
            st.stop()
        if not jd_text:
            st.error("Please upload or paste a job description.")
            st.stop()

        with st.spinner("Computing semantic similarity..."):
            similarity_result = compute_similarity(resume_text, jd_text)
        gap_result = skill_gap_analysis(resume_text, jd_text, taxonomy=full_taxonomy)
        breakdown = compute_full_breakdown(
            similarity_result["overall_score_percent"],
            gap_result["skill_overlap_percent"],
            resume_text, jd_text,
        )
        ats_result = run_ats_check(
            resume_text, len(gap_result["matched_skills"]), len(gap_result["jd_skills"])
        )
        readability_result = readability_report(resume_text)

        st.session_state["last_result"] = dict(
            resume_label=resume_label, jd_label=jd_label,
            resume_text=resume_text, jd_text=jd_text,
            similarity_result=similarity_result, gap_result=gap_result,
            breakdown=breakdown, ats_result=ats_result, readability_result=readability_result,
        )

        log_match(
            resume_label, jd_label, breakdown["final_score"],
            similarity_result["overall_score_percent"], gap_result["skill_overlap_percent"],
            gap_result["matched_skills"], gap_result["missing_skills"],
        )

        st.markdown("---")
        st.header("Results")

        c1, c2, c3 = st.columns(3)
        c1.metric("Final Score", f"{breakdown['final_score']}%")
        c2.metric("Semantic Similarity", f"{similarity_result['overall_score_percent']}%")
        c3.metric("Skill Overlap", f"{gap_result['skill_overlap_percent']}%")

        st.subheader("Score Breakdown")
        comp_rows = [
            {"Component": k.replace("_", " ").title(), "Score": v["score"],
             "Weight": f"{int(v['weight']*100)}%", "Notes": v["label"]}
            for k, v in breakdown["components"].items()
        ]
        st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

        st.subheader("Skill Coverage")
        _radar_chart(gap_result["jd_skills"], gap_result["matched_skills"])

        s1, s2 = st.columns(2)
        with s1:
            st.success("✅ Matched Skills")
            st.write(", ".join(gap_result["matched_skills"]) or "None found")
        with s2:
            st.error("❌ Missing Skills")
            st.write(", ".join(gap_result["missing_skills"]) or "None missing")

        st.subheader("🛡️ ATS Compatibility")
        st.metric("ATS Score", f"{ats_result['ats_score']}%")
        if ats_result["issues"]:
            for issue in ats_result["issues"]:
                st.warning(issue)
        else:
            st.success("No major ATS issues detected.")

        st.subheader("✍️ Readability & Clarity")
        rc1, rc2 = st.columns(2)
        rc1.metric("Avg words/sentence", readability_result["avg_words_per_sentence"])
        rc2.metric("% strong action-verb bullets", f"{readability_result['percent_strong_action_verbs']}%")
        for s in readability_result["suggestions"]:
            st.info(s)

        st.subheader("🤖 AI Gap Analysis")
        with st.spinner("Asking Gemini..."):
            ai_summary = generate_gap_summary(
                gap_result["matched_skills"], gap_result["missing_skills"], breakdown["final_score"]
            )
        st.write(ai_summary)
        st.session_state["last_result"]["ai_summary"] = ai_summary

        st.subheader("Suggested Resume Bullets")
        with st.spinner("Generating suggestions..."):
            ai_bullets = suggest_resume_bullets(resume_text, jd_text, gap_result["missing_skills"])
        st.write(ai_bullets)
        st.session_state["last_result"]["ai_bullets"] = ai_bullets

    if "last_result" in st.session_state:
        st.markdown("---")
        if st.button("📄 Generate PDF Report"):
            r = st.session_state["last_result"]
            output_path = "data/match_report.pdf"
            os.makedirs("data", exist_ok=True)
            generate_match_report_pdf(
                output_path, r["resume_label"], r["jd_label"], r["breakdown"],
                r["gap_result"]["matched_skills"], r["gap_result"]["missing_skills"],
                ats_result=r["ats_result"], readability_result=r["readability_result"],
                ai_summary=r.get("ai_summary"), ai_bullets=r.get("ai_bullets"),
            )
            with open(output_path, "rb") as f:
                st.download_button("⬇️ Download PDF Report", f, file_name="match_report.pdf",
                                    mime="application/pdf")


# =========================================================
# TAB 2: BATCH MATCH (one resume vs many JDs)
# =========================================================
with tabs[1]:
    st.subheader("One Resume vs Many Job Descriptions")
    b_resume_file = st.file_uploader("Upload resume", type=["pdf", "docx", "txt"], key="b_resume")
    b_resume_manual = st.text_area("...or paste resume text", height=120, key="b_resume_manual")

    st.markdown("**Add job descriptions** (paste each one, separated by a line containing only `---`)")
    b_jds_raw = st.text_area(
        "Job descriptions", height=200, key="b_jds",
        placeholder="Company A - Data Scientist\nFull JD text here...\n---\nCompany B - ML Engineer\nFull JD text here..."
    )

    if st.button("📚 Rank All Job Descriptions", type="primary", key="b_run"):
        resume_text = _resolve_text(b_resume_file, b_resume_manual)
        if not resume_text:
            st.error("Please upload or paste a resume.")
            st.stop()
        if not b_jds_raw.strip():
            st.error("Please paste at least one job description.")
            st.stop()

        raw_jd_blocks = [block.strip() for block in b_jds_raw.split("---") if block.strip()]
        jd_list = []
        for i, block in enumerate(raw_jd_blocks):
            lines = block.splitlines()
            label = lines[0][:60] if lines else f"JD {i+1}"
            jd_list.append({"label": label, "text": block})

        with st.spinner(f"Scoring against {len(jd_list)} job descriptions..."):
            results = batch_match_resume_to_jds(resume_text, jd_list)

        st.markdown("---")
        st.subheader(f"Ranked Results ({len(results)} job descriptions)")
        table_rows = [
            {"Rank": i + 1, "Job": r["label"], "Final Score": r["final_score"],
             "Semantic": r["semantic_score"], "Skill Overlap": r["skill_overlap_score"],
             "Missing Skills": ", ".join(r["missing_skills"][:5])}
            for i, r in enumerate(results)
        ]
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

        fig = go.Figure(go.Bar(
            x=[r["final_score"] for r in results], y=[r["label"] for r in results],
            orientation="h", marker_color="#4c72b0",
        ))
        fig.update_layout(height=max(300, 40 * len(results)), xaxis_title="Final Score (%)")
        st.plotly_chart(fig, use_container_width=True)


# =========================================================
# TAB 3: RECRUITER MODE (one JD vs many resumes)
# =========================================================
with tabs[2]:
    st.subheader("One Job Description vs Many Candidate Resumes")
    st.caption("Upload multiple resumes to rank candidates against a single job description.")

    r_jd_file = st.file_uploader("Upload job description", type=["pdf", "docx", "txt"], key="r_jd")
    r_jd_manual = st.text_area("...or paste job description", height=120, key="r_jd_manual")

    r_resume_files = st.file_uploader(
        "Upload candidate resumes (multiple allowed)", type=["pdf", "docx", "txt"],
        accept_multiple_files=True, key="r_resumes"
    )

    if st.button("🧑‍💼 Rank Candidates", type="primary", key="r_run"):
        jd_text = _resolve_text(r_jd_file, r_jd_manual)
        if not jd_text:
            st.error("Please upload or paste a job description.")
            st.stop()
        if not r_resume_files:
            st.error("Please upload at least one candidate resume.")
            st.stop()

        resume_list = []
        for f in r_resume_files:
            text = clean_text(extract_text(f, f.name))
            resume_list.append({"label": f.name, "text": text})

        with st.spinner(f"Scoring {len(resume_list)} candidates..."):
            results = batch_match_jd_to_resumes(jd_text, resume_list)

        st.markdown("---")
        st.subheader(f"Ranked Candidates ({len(results)})")
        table_rows = [
            {"Rank": i + 1, "Candidate": r["label"], "Final Score": r["final_score"],
             "Matched Skills": ", ".join(r["matched_skills"][:6])}
            for i, r in enumerate(results)
        ]
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)


# =========================================================
# TAB 4: COMPARE RESUME VERSIONS
# =========================================================
with tabs[3]:
    st.subheader("Compare Two Resume Versions Against One Job")
    cc1, cc2 = st.columns(2)
    with cc1:
        st.markdown("**Resume Version A**")
        v_a_file = st.file_uploader("Upload version A", type=["pdf", "docx", "txt"], key="v_a")
        v_a_manual = st.text_area("...or paste version A", height=120, key="v_a_manual")
        v_a_label = st.text_input("Label", value="Version A", key="v_a_label")
    with cc2:
        st.markdown("**Resume Version B**")
        v_b_file = st.file_uploader("Upload version B", type=["pdf", "docx", "txt"], key="v_b")
        v_b_manual = st.text_area("...or paste version B", height=120, key="v_b_manual")
        v_b_label = st.text_input("Label", value="Version B", key="v_b_label")

    v_jd_file = st.file_uploader("Upload job description", type=["pdf", "docx", "txt"], key="v_jd")
    v_jd_manual = st.text_area("...or paste job description", height=100, key="v_jd_manual")

    if st.button("⚖️ Compare Versions", type="primary", key="v_run"):
        text_a = _resolve_text(v_a_file, v_a_manual)
        text_b = _resolve_text(v_b_file, v_b_manual)
        jd_text = _resolve_text(v_jd_file, v_jd_manual)

        if not text_a or not text_b or not jd_text:
            st.error("Please provide both resume versions and a job description.")
            st.stop()

        with st.spinner("Comparing versions..."):
            comparison = compare_resume_versions(text_a, v_a_label, text_b, v_b_label, jd_text)

        st.markdown("---")
        st.success(f"🏆 Stronger match: **{comparison['winner']}**")

        cc1, cc2 = st.columns(2)
        with cc1:
            st.metric(v_a_label, f"{comparison[v_a_label]['final_score']}%")
            st.write("Unique matched skills:", ", ".join(comparison["skills_only_in_a"]) or "None")
        with cc2:
            st.metric(v_b_label, f"{comparison[v_b_label]['final_score']}%")
            st.write("Unique matched skills:", ", ".join(comparison["skills_only_in_b"]) or "None")


# =========================================================
# TAB 5: HISTORY
# =========================================================
with tabs[4]:
    st.subheader("📈 Match History")
    history = get_all_history()

    if not history:
        st.info("No match history yet. Run a Single Match to start tracking your progress.")
    else:
        df = pd.DataFrame(history)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["timestamp"], y=df["final_score"], mode="lines+markers", name="Final Score"
        ))
        fig.update_layout(height=350, yaxis_title="Score (%)", xaxis_title="Date")
        st.plotly_chart(fig, use_container_width=True)

        display_df = df[["timestamp", "resume_label", "jd_label", "final_score",
                          "semantic_score", "skill_overlap_score"]]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        if st.button("🗑️ Clear History"):
            clear_history()
            st.rerun()


# =========================================================
# TAB 6: CUSTOM SKILLS
# =========================================================
with tabs[5]:
    st.subheader("🏷️ Custom Skill Taxonomy")
    st.caption(
        "Add skills specific to your target roles that aren't in the built-in list. "
        "These are saved and used across all tabs."
    )

    new_skill = st.text_input("Add a skill (e.g. 'airflow', 'dbt', 'kafka')")
    if st.button("➕ Add Skill"):
        if new_skill.strip():
            add_custom_skill(new_skill)
            st.success(f"Added '{new_skill.strip().lower()}'")
            st.rerun()

    current_custom = load_custom_skills()
    st.markdown("**Your custom skills:**")
    if not current_custom:
        st.write("None added yet.")
    else:
        for skill in current_custom:
            col_a, col_b = st.columns([4, 1])
            col_a.write(skill)
            if col_b.button("Remove", key=f"remove_{skill}"):
                remove_custom_skill(skill)
                st.rerun()

    with st.expander("View built-in skill list"):
        st.write(", ".join(sorted(SKILL_TAXONOMY)))