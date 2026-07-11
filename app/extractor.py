"""
extractor.py
Handles reading text out of resumes (PDF or DOCX) and plain text job descriptions.
"""

import pdfplumber
import docx


def extract_text_from_pdf(file_path_or_buffer):
    """Extract all text from a PDF file. Works with a file path or an
    in-memory file object (like the one Streamlit's file_uploader gives you)."""
    text_parts = []
    with pdfplumber.open(file_path_or_buffer) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def extract_text_from_docx(file_path_or_buffer):
    """Extract all text from a Word (.docx) file."""
    document = docx.Document(file_path_or_buffer)
    text_parts = [para.text for para in document.paragraphs if para.text.strip()]
    return "\n".join(text_parts)


def extract_text(file_path_or_buffer, filename):
    """
    Auto-detects file type from the filename extension and extracts text.
    filename: just needs to end in .pdf, .docx, or .txt
    """
    filename_lower = filename.lower()

    if filename_lower.endswith(".pdf"):
        return extract_text_from_pdf(file_path_or_buffer)
    elif filename_lower.endswith(".docx"):
        return extract_text_from_docx(file_path_or_buffer)
    elif filename_lower.endswith(".txt"):
        if isinstance(file_path_or_buffer, str):
            with open(file_path_or_buffer, "r", encoding="utf-8") as f:
                return f.read()
        else:
            return file_path_or_buffer.read().decode("utf-8")
    else:
        raise ValueError(f"Unsupported file type for: {filename}")


def clean_text(text):
    """Basic cleanup: collapse extra whitespace/newlines."""
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)