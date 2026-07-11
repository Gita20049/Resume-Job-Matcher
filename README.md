# 📄 Resume-to-Job Matching System

An AI-powered resume-to-job matching tool that goes beyond keyword search — using semantic similarity, skill gap analysis, ATS compatibility checks, and AI-generated suggestions to help job seekers tailor their resumes effectively.

## Features

- **Single Match**: Upload a resume + job description, get a semantic match score, skill gap breakdown, ATS compatibility check, and readability analysis
- **Batch Match**: Rank one resume against multiple job descriptions at once
- **Recruiter Mode**: Rank multiple candidate resumes against one job description
- **Compare Versions**: A/B test two resume versions against the same job
- **Match History**: Track your score improvement over time (SQLite-backed)
- **Custom Skills**: Add your own skills to the detection taxonomy via the UI
- **PDF Reports**: Export a polished match report as a downloadable PDF
- **AI Suggestions**: Gemini-powered gap analysis and tailored bullet point rewrites

## Tech Stack

- **Frontend**: Streamlit
- **NLP/Matching**: Sentence-Transformers, FAISS (semantic similarity search)
- **AI**: Google Gemini API
- **Document Parsing**: pdfplumber, python-docx
- **Data Visualization**: Plotly
- **Storage**: SQLite (match history), JSON (custom skills)
- **PDF Generation**: ReportLab

## Setup

1. Clone this repo and create a virtual environment:  python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux

2. Install dependencies: pip install -r requirements.txt
 
3. Add your Gemini API key to a `.env` file in the project root: GEMINI_API_KEY=your_key_here

4. Get a free key at https://aistudio.google.com/app/apikey
5. Run the app: streamlit run app/app.py


## How It Works

Resume and job description text are chunked and embedded using Sentence-Transformers, then matched via FAISS for semantic similarity search. This is combined with keyword-based skill extraction and an experience-level heuristic into a weighted final score, alongside independent ATS and readability checks.

## Author

Built by Gitanjali Khochare
