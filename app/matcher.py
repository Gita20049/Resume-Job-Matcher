"""
matcher.py
Converts resume/JD text into chunks, embeds them with Sentence-Transformers,
and uses FAISS to compute semantic similarity between a resume and a job
description.
"""

import re
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

# Loaded once and reused - loading this model repeatedly is slow.
_MODEL_NAME = "all-MiniLM-L6-v2"
_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def chunk_text(text, max_words=60):
    """
    Splits text into chunks of roughly max_words words, breaking on
    sentence/line boundaries where possible. Small chunks give more
    precise similarity signals than embedding the whole document at once.
    """
    raw_pieces = re.split(r"(?<=[.!?])\s+|\n+", text)
    raw_pieces = [p.strip() for p in raw_pieces if p.strip()]

    chunks = []
    current_chunk_words = []

    for piece in raw_pieces:
        words = piece.split()
        if len(current_chunk_words) + len(words) > max_words and current_chunk_words:
            chunks.append(" ".join(current_chunk_words))
            current_chunk_words = []
        current_chunk_words.extend(words)

    if current_chunk_words:
        chunks.append(" ".join(current_chunk_words))

    return chunks if chunks else [text]


def embed_chunks(chunks):
    """Returns a numpy array of embeddings, one row per chunk."""
    model = get_model()
    embeddings = model.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings.astype("float32")


def build_faiss_index(embeddings):
    """Builds a FAISS index using inner product (cosine similarity, since
    embeddings are normalized)."""
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)
    return index


def compute_similarity(resume_text, jd_text, chunk_size=60, top_k=3):
    """
    Core matching function.
    1. Chunk both resume and JD text
    2. Embed all JD chunks and build a FAISS index over them
    3. For each resume chunk, find its best-matching JD chunk(s)
    4. Aggregate into one overall similarity score (0-100)
    """
    resume_chunks = chunk_text(resume_text, max_words=chunk_size)
    jd_chunks = chunk_text(jd_text, max_words=chunk_size)

    jd_embeddings = embed_chunks(jd_chunks)
    resume_embeddings = embed_chunks(resume_chunks)

    index = build_faiss_index(jd_embeddings)

    k = min(top_k, len(jd_chunks))
    scores, indices = index.search(resume_embeddings, k)

    best_scores_per_chunk = scores[:, 0]  # top-1 match for each resume chunk
    overall_similarity = float(np.mean(best_scores_per_chunk))

    # Cosine similarity is between -1 and 1; convert to a friendlier 0-100 scale
    overall_score_pct = round(((overall_similarity + 1) / 2) * 100, 2)

    chunk_matches = []
    for i, resume_chunk in enumerate(resume_chunks):
        best_jd_idx = indices[i][0]
        chunk_matches.append({
            "resume_chunk": resume_chunk,
            "best_matching_jd_chunk": jd_chunks[best_jd_idx],
            "similarity_score": round(float(scores[i][0]), 4),
        })

    return {
        "overall_score_percent": overall_score_pct,
        "num_resume_chunks": len(resume_chunks),
        "num_jd_chunks": len(jd_chunks),
        "chunk_matches": chunk_matches,
    }