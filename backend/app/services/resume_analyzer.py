"""
Module 4: AI Resume Analyzer (Open-source NLP & Explainable ATS Scoring).

Supports PDF, DOCX, and TXT resumes.
- Detects scanned/unreadable PDFs gracefully.
- Extracts skills, education, projects, experience, certifications.
- Analyzes grammar, formatting, strengths, weaknesses, and missing keywords.
- Calculates transparent ATS score + Resume Quality score with explicit breakdown.
- Matches ONLY against predefined engineering job roles in PostgreSQL (never manual JD).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from docx import Document as DocxDocument
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.career import JobRole

# Curated engineering & CS skills lexicon
SKILLS_CATALOG: List[str] = [
    "python", "java", "c++", "c#", "c", "javascript", "typescript", "go", "rust", "kotlin", "swift", "php", "ruby", "scala", "r",
    "react", "react.js", "next.js", "angular", "vue", "html", "html5", "css", "css3", "tailwind css", "bootstrap", "redux",
    "node.js", "express", "fastapi", "django", "flask", "spring boot", "spring", "asp.net", "graphql", "rest api", "microservices",
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "oracle", "sql", "nosql", "sqlalchemy", "prisma",
    "pandas", "numpy", "scikit-learn", "pytorch", "tensorflow", "keras", "xgboost", "lightgbm", "opencv", "nltk", "spacy",
    "hugging face", "transformers", "langchain", "nlp", "computer vision", "deep learning", "machine learning", "data analysis",
    "power bi", "tableau", "excel", "matplotlib", "seaborn", "statistics", "a/b testing", "spark", "hadoop", "airflow", "etl",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible", "jenkins", "github actions", "ci/cd", "linux", "bash", "git",
    "cybersecurity", "network security", "penetration testing", "owasp", "siem", "wireshark", "nmap", "burp suite", "cryptography", "iam",
    "embedded c", "rtos", "arm cortex", "microcontrollers", "arduino", "raspberry pi", "esp32", "uart", "spi", "i2c", "can bus", "pcb design",
    "verilog", "systemverilog", "vhdl", "fpga", "asic", "rtl design", "synthesis", "static timing analysis", "uvm", "vivado", "cadence",
    "autocad", "solidworks", "ansys", "catia", "creo", "thermodynamics", "fluid mechanics", "fea", "cad", "cam", "manufacturing",
    "staad.pro", "etabs", "revit", "primavera", "surveying", "structural analysis", "concrete technology", "geotechnical",
    "matlab", "simulink", "plc", "scada", "hmi", "ladder logic", "robotics", "control systems", "power systems", "etap", "circuit design",
    "agile", "scrum", "unit testing", "pytest", "junit", "selenium", "system design", "data structures", "algorithms", "oop",
]

ACTION_VERBS = {
    "architected", "automated", "built", "configured", "created", "decreased", "delivered", "deployed", "designed",
    "developed", "engineered", "enhanced", "established", "evaluated", "executed", "implemented", "improved",
    "increased", "integrated", "launched", "led", "migrated", "modeled", "optimized", "orchestrated", "reduced",
    "refactored", "researched", "resolved", "scaled", "simulated", "streamlined", "tested", "trained", "validated",
}

WEAK_PHRASES = [
    "i am", "i have", "my name is", "responsible for", "worked on", "helped with", "good knowledge of",
    "hardworking", "team player", "references available upon request",
]


def extract_resume_text(file_path: Path, file_type: str) -> tuple[str, bool, Optional[str]]:
    ext = file_type.lower().lstrip(".")
    try:
        if ext == "txt":
            raw = file_path.read_text(encoding="utf-8", errors="replace").strip()
            if len(raw) < 40:
                return raw, False, "TXT file contains insufficient readable text (< 40 characters)."
            return raw, True, None

        if ext == "docx":
            doc = DocxDocument(str(file_path))
            parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for tbl in doc.tables:
                for row in tbl.rows:
                    row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_txt:
                        parts.append(row_txt)
            text = "\n".join(parts).strip()
            if len(text) < 40:
                return text, False, "DOCX contains insufficient readable text."
            return text, True, None

        if ext == "pdf":
            reader = PdfReader(str(file_path))
            if getattr(reader, "is_encrypted", False):
                return "", False, "PDF is encrypted/password-protected and cannot be parsed."
            pages_text = []
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    pages_text.append(t.strip())
            text = "\n".join(pages_text).strip()
            alpha_count = sum(1 for ch in text if ch.isalpha())
            if len(text) < 40 or alpha_count < 25:
                return (
                    text,
                    False,
                    "This PDF appears to be a scanned image or lacks an embedded text layer. Please upload a text-selectable PDF, DOCX, or TXT resume.",
                )
            return text, True, None
    except Exception as exc:
        return "", False, f"Failed to parse {ext.upper()} resume: {exc}"

    return "", False, f"Unsupported resume format: {ext}"


def _extract_section_lines(text: str, headers: List[str]) -> List[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    all_headers = {
        "education", "academic", "qualifications", "experience", "work experience", "internship", "internships",
        "projects", "academic projects", "key projects", "skills", "technical skills", "certifications",
        "certificates", "achievements", "awards", "summary", "objective", "profile",
    }
    captured: List[str] = []
    in_section = False
    target_set = {h.lower() for h in headers}

    for ln in lines:
        cleaned = re.sub(r"[:\-–|]+$", "", ln).strip().lower()
        if cleaned in target_set or any(cleaned.startswith(h) and len(cleaned) <= len(h) + 12 for h in target_set):
            in_section = True
            continue
        if in_section:
            if cleaned in all_headers:
                break
            captured.append(ln)
            if len(captured) >= 12:
                break
    return captured


def _extract_skills_from_text(text: str) -> List[str]:
    lower = text.lower()
    found = []
    for skill in SKILLS_CATALOG:
        # Word-boundary-aware check handling symbols like C++, C#, Node.js
        pattern = r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])"
        if re.search(pattern, lower):
            found.append(skill.title() if len(skill) > 3 and "." not in skill else skill.upper() if len(skill) <= 3 else skill)
    # Deduplicate preserving order
    seen = set()
    unique = []
    for s in found:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            unique.append(s)
    return unique


def analyze_resume_content(
    text: str,
    is_readable: bool,
    parse_warning: Optional[str],
    job_role: Optional[JobRole] = None,
) -> Dict[str, Any]:
    if not is_readable or not text.strip():
        return {
            "ats_score": 0.0,
            "quality_score": 0.0,
            "skill_match_score": 0.0 if job_role else None,
            "score_breakdown": {
                "readability": 0,
                "contact_and_links": 0,
                "section_completeness": 0,
                "technical_skills_density": 0,
                "quantified_impact_and_verbs": 0,
                "formatting_and_length": 0,
                "explanation": "Resume text could not be extracted cleanly (e.g., scanned image PDF).",
            },
            "extracted_skills": [],
            "education": [],
            "projects": [],
            "experience": [],
            "certifications": [],
            "grammar_feedback": [parse_warning or "Unreadable resume document."],
            "formatting_feedback": ["Upload a text-based PDF, DOCX, or TXT file so ATS parsers can read your content."],
            "strengths": [],
            "weaknesses": ["Unreadable or scanned resume text cannot be indexed by Applicant Tracking Systems."],
            "missing_keywords": job_role.required_skills if job_role else [],
            "suggestions": ["Export your resume directly as a text-selectable PDF from Word/LaTeX/Google Docs or upload DOCX."],
        }

    lower = text.lower()
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    extracted_skills = _extract_skills_from_text(text)
    education = _extract_section_lines(text, ["education", "academic", "qualifications"])
    projects = _extract_section_lines(text, ["projects", "academic projects", "key projects"])
    experience = _extract_section_lines(text, ["experience", "work experience", "internship", "internships"])
    certifications = _extract_section_lines(text, ["certifications", "certificates", "licenses"])

    if not education:
        edu_matches = [ln for ln in lines if re.search(r"\b(b\.?tech|b\.?e|m\.?tech|bachelor|master|cgpa|gpa|university|college)\b", ln, re.I)]
        education = edu_matches[:5]

    has_email = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text))
    has_phone = bool(re.search(r"(\+?\d[\d\s\-]{8,14}\d)", text))
    has_links = bool(re.search(r"(github\.com|linkedin\.com|portfolio|http)", lower))

    # Component scores (transparent, additive to 100 for ATS Score)
    contact_pts = (6 if has_email else 0) + (5 if has_phone else 0) + (4 if has_links else 0)  # /15
    section_pts = (
        (6 if education else 0)
        + (5 if extracted_skills else 0)
        + (5 if projects else 0)
        + (5 if experience else 0)
        + (4 if certifications else 0)
    )  # /25
    skill_pts = min(25.0, round(len(extracted_skills) * 2.1, 1))  # /25

    action_hits = sum(1 for v in ACTION_VERBS if re.search(rf"\b{re.escape(v)}\b", lower))
    quant_hits = len(re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\s*(?:ms|x|users|students|records|hours|projects|days)\b", lower))
    impact_pts = min(20.0, round(min(action_hits, 8) * 1.5 + min(quant_hits, 4) * 2.0, 1))  # /20

    if 220 <= word_count <= 750:
        length_pts = 10.0
    elif 140 <= word_count < 220 or 750 < word_count <= 1000:
        length_pts = 7.0
    else:
        length_pts = 4.0

    bullet_lines = sum(1 for ln in lines if ln.startswith(("-", "*", "•", "–")))
    format_pts = round(length_pts + (5.0 if bullet_lines >= 4 else 2.5 if bullet_lines >= 1 else 0.0), 1)  # /15

    ats_score = round(min(100.0, contact_pts + section_pts + skill_pts + impact_pts + format_pts), 1)

    # Grammar & writing checks
    grammar_feedback: List[str] = []
    weak_hits = [p for p in WEAK_PHRASES if p in lower]
    if weak_hits:
        grammar_feedback.append(f"Replace passive or first-person phrases ({', '.join(weak_hits[:4])}) with strong action verbs.")
    if re.search(r"  {2,}", text):
        grammar_feedback.append("Detected multiple consecutive spaces; normalize spacing for cleaner ATS parsing.")
    long_lines = [ln for ln in lines if len(ln) > 160]
    if len(long_lines) >= 2:
        grammar_feedback.append(f"Found {len(long_lines)} overly long paragraph lines (>160 chars). Break them into concise bullet points.")
    if action_hits < 4:
        grammar_feedback.append("Use more strong engineering action verbs (e.g., Developed, Architected, Automated, Validated).")
    if not grammar_feedback:
        grammar_feedback.append("Concise action-oriented phrasing detected with no major passive-language issues.")

    # Formatting diagnostics
    formatting_feedback: List[str] = []
    if word_count < 180:
        formatting_feedback.append(f"Resume is brief ({word_count} words). Aim for 250–650 words detailing projects and measurable outcomes.")
    elif word_count > 850:
        formatting_feedback.append(f"Resume is dense ({word_count} words). Trim to 1–2 concise pages for graduate/entry-level roles.")
    else:
        formatting_feedback.append(f"Word count ({word_count} words) is well balanced for ATS screening.")

    if bullet_lines < 3:
        formatting_feedback.append("Add structured bullet points under Projects and Experience for rapid recruiter scanning.")
    if not has_links:
        formatting_feedback.append("Include GitHub, LinkedIn, or portfolio URLs to substantiate technical projects.")

    quality_score = round(
        max(
            0.0,
            min(
                100.0,
                ats_score * 0.72 + (12.0 if not weak_hits else 4.0) + min(16.0, action_hits * 1.6 + quant_hits * 2.0),
            ),
        ),
        1,
    )

    strengths: List[str] = []
    weaknesses: List[str] = []

    if len(extracted_skills) >= 8:
        strengths.append(f"Strong technical breadth with {len(extracted_skills)} recognized engineering skills.")
    else:
        weaknesses.append("Limited recognized technical keywords; list core tools, frameworks, and standards explicitly.")

    if projects:
        strengths.append("Includes dedicated Projects section demonstrating applied engineering work.")
    else:
        weaknesses.append("Missing a clearly labeled Projects section.")

    if quant_hits >= 2:
        strengths.append(f"Contains {quant_hits} quantified metrics/achievements.")
    else:
        weaknesses.append("Lacks quantified outcomes (e.g., %, latency reduction, accuracy, scale).")

    if not certifications:
        weaknesses.append("No certifications listed; adding domain-relevant credentials boosts shortlisting.")
    else:
        strengths.append("Includes verified certifications or coursework.")

    missing_keywords: List[str] = []
    skill_match_score: Optional[float] = None
    suggestions: List[str] = []

    if job_role is not None:
        req = [s.lower() for s in (job_role.required_skills or [])]
        pref = [s.lower() for s in (job_role.preferred_skills or [])]
        resume_skill_set = {s.lower() for s in extracted_skills}

        matched_req = [s for s in req if s in resume_skill_set or re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9])", lower)]
        matched_pref = [s for s in pref if s in resume_skill_set or re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9])", lower)]

        req_ratio = len(matched_req) / max(len(req), 1)
        pref_ratio = len(matched_pref) / max(len(pref), 1) if pref else req_ratio

        # Lexical TF-IDF alignment with predefined job role description
        role_doc = f"{job_role.title} {job_role.description} {' '.join(req)} {' '.join(pref)}"
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        mat = vec.fit_transform([role_doc, text])
        jd_sim = float(cosine_similarity(mat[0], mat[1])[0][0])

        skill_match_score = round(min(100.0, (0.65 * req_ratio + 0.20 * pref_ratio + 0.15 * min(jd_sim * 2.0, 1.0)) * 100.0), 1)
        missing_keywords = [s for s in (job_role.required_skills or []) if s.lower() not in set(matched_req)]

        if matched_req:
            strengths.append(f"Matched {len(matched_req)}/{len(req)} core skills for {job_role.title}: {', '.join(matched_req[:6])}.")
        if missing_keywords:
            weaknesses.append(f"Missing {len(missing_keywords)} required keywords for {job_role.title}: {', '.join(missing_keywords[:6])}.")
            suggestions.append(f"Add verifiable projects or coursework covering: {', '.join(missing_keywords[:5])}.")

    if not has_links:
        suggestions.append("Add clickable GitHub and LinkedIn URLs in your header.")
    if quant_hits < 2:
        suggestions.append("Quantify at least 2–3 bullet points with measurable impact (%, speed, accuracy, or scale).")
    if not suggestions:
        suggestions.append("Resume is well-structured; tailor bullet ordering so top role-relevant projects appear first.")

    breakdown = {
        "contact_and_links": round(contact_pts, 1),
        "contact_max": 15,
        "section_completeness": round(section_pts, 1),
        "section_max": 25,
        "technical_skills_density": round(skill_pts, 1),
        "skills_max": 25,
        "quantified_impact_and_verbs": round(impact_pts, 1),
        "impact_max": 20,
        "formatting_and_length": round(format_pts, 1),
        "formatting_max": 15,
        "word_count": word_count,
        "formula": "ATS Score = Contact(15) + Sections(25) + Technical Skills(25) + Action Verbs & Metrics(20) + Length & Bullets(15)",
    }

    return {
        "ats_score": ats_score,
        "quality_score": quality_score,
        "skill_match_score": skill_match_score,
        "score_breakdown": breakdown,
        "extracted_skills": extracted_skills,
        "education": education,
        "projects": projects,
        "experience": experience,
        "certifications": certifications,
        "grammar_feedback": grammar_feedback,
        "formatting_feedback": formatting_feedback,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_keywords": missing_keywords,
        "suggestions": suggestions,
    }
