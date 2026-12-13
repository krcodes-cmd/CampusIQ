"""
Module 1: College-Isolated AI Admission Assistant.

Uses open-source sentence-transformers (all-MiniLM-L6-v2) + Scikit-learn TF-IDF cosine similarity
over verified CollegeAdmissionInfo records belonging strictly to the requested college_id.
Never fabricates admission rules, fees, or deadlines when verified data is absent.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.tenant import College, CollegeAdmissionInfo, Course

logger = logging.getLogger(__name__)

_EMBEDDER = None
_EMBEDDER_TRIED = False

CATEGORY_KEYWORDS = {
    "fees": ["fee", "fees", "tuition", "cost", "payment", "hostel", "installment", "price", "charge"],
    "eligibility": ["eligib", "criteria", "qualif", "percentage", "marks", "cutoff", "entrance", "jee", "gate", "12th"],
    "documents": ["document", "certificate", "marksheet", "id proof", "aadhaar", "photo", "transfer", "migration", "upload"],
    "deadlines": ["deadline", "last date", "schedule", "timeline", "when", "date", "closing", "counseling"],
    "procedures": ["process", "procedure", "apply", "how to", "step", "registration", "admission process", "counseling"],
    "courses": ["course", "branch", "program", "btech", "b.tech", "mtech", "seat", "intake", "duration", "department"],
    "scholarships": ["scholarship", "waiver", "financial aid", "merit", "concession"],
    "contact": ["contact", "phone", "email", "address", "helpdesk", "office", "timing"],
}


def get_sentence_embedder():
    global _EMBEDDER, _EMBEDDER_TRIED
    if _EMBEDDER_TRIED:
        return _EMBEDDER
    _EMBEDDER_TRIED = True
    try:
        from sentence_transformers import SentenceTransformer

        _EMBEDDER = SentenceTransformer(settings.EMBEDDING_MODEL, device="cpu")
        logger.info("Loaded SentenceTransformer model: %s", settings.EMBEDDING_MODEL)
    except Exception as exc:
        logger.warning("SentenceTransformer unavailable, using TF-IDF fallback: %s", exc)
        _EMBEDDER = None
    return _EMBEDDER


def _detect_intent_category(query: str) -> Optional[str]:
    q = query.lower()
    best_cat = None
    best_hits = 0
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in q)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def answer_admission_query(db: Session, college_id: int, question: str) -> Dict[str, Any]:
    college = db.query(College).filter(College.id == college_id, College.is_active.is_(True)).first()
    if college is None:
        return {
            "college_id": college_id,
            "college_name": None,
            "answer": "This institution is not active or could not be found in CampusIQ.",
            "grounded": False,
            "confidence": 0.0,
            "sources": [],
        }

    records = (
        db.query(CollegeAdmissionInfo)
        .filter(CollegeAdmissionInfo.college_id == college_id)
        .all()
    )
    courses = db.query(Course).filter(Course.college_id == college_id).all()

    docs: List[Dict[str, Any]] = []
    for r in records:
        docs.append(
            {
                "id": f"info-{r.id}",
                "category": r.category,
                "title": r.title,
                "content": r.content,
                "search_text": f"{r.category} {r.title}. {r.content}",
            }
        )
    for c in courses:
        docs.append(
            {
                "id": f"course-{c.id}",
                "category": "courses",
                "title": f"{c.name} ({c.code})",
                "content": (
                    f"Course: {c.name} ({c.code}). Duration: {c.duration_semesters} semesters. "
                    f"Annual Tuition Fee: INR {c.annual_fee:,.0f}. Intake Capacity: {c.intake_capacity} seats. "
                    f"Eligibility: {c.eligibility_criteria}"
                ),
                "search_text": (
                    f"course program fee eligibility intake {c.name} {c.code} "
                    f"{c.eligibility_criteria} {c.annual_fee}"
                ),
            }
        )

    if not docs:
        return {
            "college_id": college.id,
            "college_name": college.name,
            "answer": (
                f"Verified admission information for {college.name} is not available in the platform knowledge base yet. "
                f"Please contact the college admission office directly at {college.official_email}."
            ),
            "grounded": False,
            "confidence": 0.0,
            "sources": [],
        }

    clean_q = re.sub(r"\s+", " ", question.strip())
    if len(clean_q) < 2:
        return {
            "college_id": college.id,
            "college_name": college.name,
            "answer": "Please enter a specific admission question about courses, eligibility, fees, documents, procedures, or deadlines.",
            "grounded": False,
            "confidence": 0.0,
            "sources": [],
        }

    corpus = [d["search_text"] for d in docs]
    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    tfidf_mat = vec.fit_transform(corpus + [clean_q])
    tfidf_sims = cosine_similarity(tfidf_mat[-1], tfidf_mat[:-1]).flatten()

    embedder = get_sentence_embedder()
    if embedder is not None:
        embeddings = embedder.encode(corpus + [clean_q], normalize_embeddings=True)
        q_emb = embeddings[-1]
        doc_embs = embeddings[:-1]
        sem_sims = np.dot(doc_embs, q_emb)
        # Hybrid score: 65% semantic similarity + 35% lexical TF-IDF
        scores = 0.65 * np.clip(sem_sims, 0.0, 1.0) + 0.35 * np.clip(tfidf_sims, 0.0, 1.0)
        threshold = 0.30
    else:
        scores = np.clip(tfidf_sims, 0.0, 1.0)
        threshold = 0.22

    intent_cat = _detect_intent_category(clean_q)
    if intent_cat:
        for i, d in enumerate(docs):
            if d["category"] == intent_cat and scores[i] >= 0.25:
                scores[i] += 0.10

    ranked_indices = np.argsort(scores)[::-1]
    top_idx = int(ranked_indices[0])
    top_score = float(scores[top_idx])

    # Strict grounding threshold so unrelated questions never hallucinate
    if top_score < threshold:
        return {
            "college_id": college.id,
            "college_name": college.name,
            "answer": (
                f"That information is not available in the verified admission records for {college.name}. "
                f"I can only answer using official data published by {college.name} (courses, eligibility, fees, "
                f"documents, deadlines, scholarships, and procedures). For further assistance, contact {college.official_email}."
            ),
            "grounded": False,
            "confidence": round(min(top_score, 1.0), 3),
            "sources": [],
        }

    selected = []
    for idx in ranked_indices[:3]:
        sc = float(scores[int(idx)])
        if sc >= max(0.22, top_score * 0.65):
            selected.append((docs[int(idx)], sc))

    answer_parts = [f"Based on verified admission records for **{college.name}**:\n"]
    sources = []
    for doc, sc in selected:
        answer_parts.append(f"**{doc['title']}**\n{doc['content']}")
        sources.append(
            {
                "id": doc["id"],
                "category": doc["category"],
                "title": doc["title"],
                "relevance": round(min(sc, 1.0), 3),
            }
        )

    return {
        "college_id": college.id,
        "college_name": college.name,
        "answer": "\n\n".join(answer_parts),
        "grounded": True,
        "confidence": round(min(top_score, 1.0), 3),
        "sources": sources,
    }
