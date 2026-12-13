from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import assert_student_record_access, get_current_user, log_activity, require_roles
from app.models.career import CareerRecommendation, CareerSkill
from app.models.user import Student, User
from app.schemas import CareerProfileUpdateRequest
from app.services.career_engine import generate_career_recommendations

router = APIRouter(prefix="/api/career", tags=["Module 5: Career Recommendation Engine"])


def _serialize_rec(rec: CareerRecommendation) -> dict:
    return {
        "id": rec.id,
        "student_id": rec.student_id,
        "job_role_id": rec.job_role_id,
        "job_role_title": rec.job_role.title if rec.job_role else None,
        "branch": rec.job_role.branch if rec.job_role else None,
        "industry": rec.job_role.industry if rec.job_role else None,
        "description": rec.job_role.description if rec.job_role else None,
        "match_score": rec.match_score,
        "skill_score": rec.skill_score,
        "interest_score": rec.interest_score,
        "education_score": rec.education_score,
        "rationale": rec.rationale,
        "possessed_skills": rec.possessed_skills,
        "missing_skills": rec.missing_skills,
        "skill_gaps": rec.skill_gaps,
        "recommended_courses": rec.recommended_courses,
        "recommended_certifications": rec.recommended_certifications,
        "created_at": rec.created_at.isoformat(),
    }


@router.get("/skills")
def list_career_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    skills = db.query(CareerSkill).order_by(CareerSkill.category.asc(), CareerSkill.name.asc()).all()
    return {
        "skills": [
            {"id": s.id, "name": s.name, "category": s.category, "branch": s.branch, "description": s.description}
            for s in skills
        ]
    }


@router.put("/profile")
def update_career_profile(
    payload: CareerProfileUpdateRequest,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    student = current_user.student_profile
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not found.")

    student.skills = [{"name": s.name.strip(), "level": s.level} for s in payload.skills if s.name.strip()]
    student.interests = [i.strip() for i in payload.interests if i.strip()]
    db.flush()

    recs = generate_career_recommendations(db, student, top_k=6)
    log_activity(db, user=current_user, action="update_career_profile", resource_type="student", resource_id=student.id)
    db.commit()
    for r in recs:
        db.refresh(r)

    rows = (
        db.query(CareerRecommendation)
        .options(joinedload(CareerRecommendation.job_role))
        .filter(CareerRecommendation.student_id == student.id)
        .order_by(CareerRecommendation.match_score.desc())
        .all()
    )
    return {"recommendations": [_serialize_rec(r) for r in rows]}


@router.post("/recommend")
def run_career_recommender(
    student_id: Optional[int] = None,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    if current_user.role.name == "student":
        student = current_user.student_profile
    elif student_id is not None:
        student = db.query(Student).options(joinedload(Student.department), joinedload(Student.course)).filter(Student.id == student_id).first()
    else:
        raise HTTPException(status_code=400, detail="student_id is required.")

    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    assert_student_record_access(db, current_user, student)

    generate_career_recommendations(db, student, top_k=6)
    db.commit()

    rows = (
        db.query(CareerRecommendation)
        .options(joinedload(CareerRecommendation.job_role))
        .filter(CareerRecommendation.student_id == student.id)
        .order_by(CareerRecommendation.match_score.desc())
        .all()
    )
    return {"recommendations": [_serialize_rec(r) for r in rows]}


@router.get("/recommendations")
def get_career_recommendations(
    student_id: Optional[int] = None,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    if current_user.role.name == "student":
        target_sid = current_user.student_profile.id if current_user.student_profile else None
        if target_sid is None:
            return {"recommendations": []}
    elif student_id is not None:
        st = db.query(Student).filter(Student.id == student_id).first()
        if st is None:
            raise HTTPException(status_code=404, detail="Student not found.")
        assert_student_record_access(db, current_user, st)
        target_sid = st.id
    else:
        raise HTTPException(status_code=400, detail="student_id parameter is required.")

    rows = (
        db.query(CareerRecommendation)
        .options(joinedload(CareerRecommendation.job_role))
        .filter(CareerRecommendation.student_id == target_sid)
        .order_by(CareerRecommendation.match_score.desc())
        .all()
    )
    return {"recommendations": [_serialize_rec(r) for r in rows]}
