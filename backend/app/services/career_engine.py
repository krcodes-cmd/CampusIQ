"""
Module 5: Explainable Career Recommendation Engine.

Matches student skills (with proficiency levels 1-5), stated interests, and
educational background (department/course + latest resume skills) against
structured engineering job roles using explainable hybrid scoring.
"""
from __future__ import annotations

from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.models.career import CareerRecommendation, JobRole, ResumeAnalysis
from app.models.user import Student


def _normalize_student_skills(student: Student, latest_resume_skills: List[str]) -> Dict[str, int]:
    """Return {lowercase_skill: proficiency_1_to_5}."""
    skill_map: Dict[str, int] = {}
    for item in (student.skills or []):
        if isinstance(item, dict):
            name = str(item.get("name", "")).strip().lower()
            lvl = int(item.get("level", 3))
            if name:
                skill_map[name] = max(1, min(5, lvl))
        elif isinstance(item, str) and item.strip():
            skill_map[item.strip().lower()] = 3

    for rs in latest_resume_skills:
        key = rs.strip().lower()
        if key and key not in skill_map:
            skill_map[key] = 3
    return skill_map


def _branch_affinity(dept_name: str, course_name: str, role: JobRole) -> float:
    text = f"{dept_name} {course_name}".lower()
    is_cs_student = any(k in text for k in ["computer", "cse", "information technology", "it", "software", "data", "ai", "cyber"])
    is_ece_student = any(k in text for k in ["electronics", "ece", "communication", "vlsi", "embedded", "electrical", "eee"])
    is_mech_student = any(k in text for k in ["mechanical", "mechatronics", "robotics", "automation", "production"])
    is_civil_student = any(k in text for k in ["civil", "structural", "construction"])

    title_l = role.title.lower()
    if role.branch == "Computer Science / IT":
        if is_cs_student:
            return 1.0
        if is_ece_student:
            return 0.72
        return 0.45

    # Other Engineering roles
    if is_ece_student and any(k in title_l for k in ["electronics", "embedded", "vlsi", "electrical", "automation"]):
        return 1.0
    if is_mech_student and any(k in title_l for k in ["mechanical", "automation"]):
        return 1.0
    if is_civil_student and "civil" in title_l:
        return 1.0
    if is_cs_student and any(k in title_l for k in ["embedded", "automation"]):
        return 0.65
    return 0.40


def generate_career_recommendations(db: Session, student: Student, top_k: int = 6) -> List[CareerRecommendation]:
    roles = db.query(JobRole).order_by(JobRole.id.asc()).all()
    if not roles:
        return []

    latest_analysis = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.student_id == student.id)
        .order_by(ResumeAnalysis.analyzed_at.desc())
        .first()
    )
    resume_skills = latest_analysis.extracted_skills if latest_analysis else []
    student_skill_map = _normalize_student_skills(student, resume_skills)

    interests_list = [str(i).strip() for i in (student.interests or []) if str(i).strip()]
    dept_name = student.department.name if student.department else ""
    course_name = student.course.name if student.course else ""
    student_profile_text = f"{dept_name} {course_name} {' '.join(interests_list)} {' '.join(student_skill_map.keys())}".strip()

    role_docs = [
        f"{r.title} {r.branch} {r.industry} {r.description} {' '.join(r.required_skills or [])} {' '.join(r.preferred_skills or [])}"
        for r in roles
    ]
    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    tfidf = vec.fit_transform(role_docs + [student_profile_text or "engineering"])
    interest_sims = cosine_similarity(tfidf[-1], tfidf[:-1]).flatten()

    scored_rows = []
    for idx, role in enumerate(roles):
        req_skills = [str(s) for s in (role.required_skills or [])]
        pref_skills = [str(s) for s in (role.preferred_skills or [])]
        req_levels: Dict[str, int] = role.skill_levels or {}

        possessed: List[Dict[str, Any]] = []
        missing: List[str] = []
        skill_gaps: List[Dict[str, Any]] = []
        earned_weight = 0.0
        total_weight = 0.0

        for sk in req_skills:
            sk_l = sk.lower()
            target_lvl = int(req_levels.get(sk, req_levels.get(sk_l, 3)))
            total_weight += target_lvl
            cur_lvl = student_skill_map.get(sk_l, 0)
            if cur_lvl > 0:
                earned_weight += min(cur_lvl, target_lvl)
                possessed.append({"skill": sk, "current_level": cur_lvl, "required_level": target_lvl})
                if cur_lvl < target_lvl:
                    skill_gaps.append(
                        {
                            "skill": sk,
                            "current_level": cur_lvl,
                            "required_level": target_lvl,
                            "gap": target_lvl - cur_lvl,
                            "status": "Needs Strengthening",
                        }
                    )
            else:
                missing.append(sk)
                skill_gaps.append(
                    {
                        "skill": sk,
                        "current_level": 0,
                        "required_level": target_lvl,
                        "gap": target_lvl,
                        "status": "Missing",
                    }
                )

        pref_hits = sum(1 for p in pref_skills if p.lower() in student_skill_map)
        pref_bonus = (pref_hits / max(len(pref_skills), 1)) * 0.15 if pref_skills else 0.0

        skill_score = min(1.0, (earned_weight / max(total_weight, 1.0)) + pref_bonus)
        interest_score = float(min(1.0, interest_sims[idx] * 2.2)) if interests_list or student_skill_map else 0.25
        education_score = _branch_affinity(dept_name, course_name, role)

        # Weighted explainable match score: 50% skills + 25% interest alignment + 25% academic branch fit
        overall = round((0.50 * skill_score + 0.25 * interest_score + 0.25 * education_score) * 100.0, 1)

        possessed_names = [p["skill"] for p in possessed]
        rationale_parts = [f"Aligned with your {dept_name or 'engineering'} background"]
        if possessed_names:
            rationale_parts.append(f"you already hold {len(possessed_names)}/{len(req_skills)} required skills ({', '.join(possessed_names[:4])})")
        if interests_list:
            rationale_parts.append(f"and matches your stated interests ({', '.join(interests_list[:3])})")
        if missing:
            rationale_parts.append(f"Focus on closing gaps in {', '.join(missing[:3])}.")

        scored_rows.append(
            {
                "role": role,
                "match_score": overall,
                "skill_score": round(skill_score * 100.0, 1),
                "interest_score": round(interest_score * 100.0, 1),
                "education_score": round(education_score * 100.0, 1),
                "rationale": "; ".join(rationale_parts),
                "possessed_skills": possessed,
                "missing_skills": missing,
                "skill_gaps": skill_gaps,
            }
        )

    scored_rows.sort(key=lambda r: r["match_score"], reverse=True)
    top_rows = scored_rows[:top_k]

    # Replace previous saved recommendations for this student cleanly
    db.query(CareerRecommendation).filter(CareerRecommendation.student_id == student.id).delete()
    created: List[CareerRecommendation] = []
    for item in top_rows:
        role = item["role"]
        rec = CareerRecommendation(
            college_id=student.college_id,
            student_id=student.id,
            job_role_id=role.id,
            match_score=item["match_score"],
            skill_score=item["skill_score"],
            interest_score=item["interest_score"],
            education_score=item["education_score"],
            rationale=item["rationale"],
            possessed_skills=item["possessed_skills"],
            missing_skills=item["missing_skills"],
            skill_gaps=item["skill_gaps"],
            recommended_courses=role.recommended_courses or [],
            recommended_certifications=role.recommended_certifications or [],
        )
        db.add(rec)
        created.append(rec)

    db.flush()
    return created
