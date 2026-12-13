from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import (
    assert_college_access,
    assert_student_record_access,
    get_current_user,
    log_activity,
    require_roles,
)
from app.core.uploads import resolve_upload_path, save_validated_upload
from app.models.career import JobRole, Resume, ResumeAnalysis
from app.models.user import Student, User
from app.schemas import ResumeAnalyzeRequest
from app.services.resume_analyzer import analyze_resume_content, extract_resume_text

router = APIRouter(prefix="/api/resumes", tags=["Module 4: AI Resume Analyzer"])


def _serialize_analysis(a: ResumeAnalysis) -> dict:
    return {
        "id": a.id,
        "resume_id": a.resume_id,
        "student_id": a.student_id,
        "job_role_id": a.job_role_id,
        "job_role_title": a.job_role.title if a.job_role else None,
        "ats_score": a.ats_score,
        "quality_score": a.quality_score,
        "skill_match_score": a.skill_match_score,
        "score_breakdown": a.score_breakdown,
        "extracted_skills": a.extracted_skills,
        "education": a.education,
        "projects": a.projects,
        "experience": a.experience,
        "certifications": a.certifications,
        "grammar_feedback": a.grammar_feedback,
        "formatting_feedback": a.formatting_feedback,
        "strengths": a.strengths,
        "weaknesses": a.weaknesses,
        "missing_keywords": a.missing_keywords,
        "suggestions": a.suggestions,
        "analyzed_at": a.analyzed_at.isoformat(),
    }


@router.get("/job-roles")
def list_predefined_job_roles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    roles = db.query(JobRole).order_by(JobRole.branch.asc(), JobRole.id.asc()).all()
    return {
        "job_roles": [
            {
                "id": r.id,
                "title": r.title,
                "branch": r.branch,
                "industry": r.industry,
                "description": r.description,
                "required_skills": r.required_skills,
                "preferred_skills": r.preferred_skills,
                "experience_level": r.experience_level,
            }
            for r in roles
        ]
    }


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_resume(
    file: UploadFile = File(...),
    job_role_id: Optional[int] = Form(default=None),
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    student = current_user.student_profile
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not found.")

    rel_path, clean_name, size = await save_validated_upload(
        file,
        subdir=f"resumes/college_{student.college_id}",
        allowed_extensions=["pdf", "docx", "txt"],
    )
    ext = Path(clean_name).suffix.lower().lstrip(".")
    abs_path = resolve_upload_path(rel_path)

    extracted_text, is_readable, parse_warning = extract_resume_text(abs_path, ext)

    resume = Resume(
        college_id=student.college_id,
        student_id=student.id,
        file_name=clean_name,
        file_type=ext,
        file_path=rel_path,
        file_size=size,
        extracted_text=extracted_text,
        is_readable=is_readable,
        parse_warning=parse_warning,
    )
    db.add(resume)
    db.flush()

    role = None
    if job_role_id is not None:
        role = db.query(JobRole).filter(JobRole.id == job_role_id).first()
        if role is None:
            raise HTTPException(status_code=404, detail="Selected predefined job role not found.")

    result = analyze_resume_content(extracted_text, is_readable, parse_warning, job_role=role)
    analysis = ResumeAnalysis(
        college_id=student.college_id,
        resume_id=resume.id,
        student_id=student.id,
        job_role_id=role.id if role else None,
        **result,
    )
    db.add(analysis)
    log_activity(db, user=current_user, action="upload_resume", resource_type="resume", resource_id=resume.id)
    db.commit()
    db.refresh(resume)
    db.refresh(analysis)
    if role:
        analysis.job_role = role

    return {
        "resume": {
            "id": resume.id,
            "file_name": resume.file_name,
            "file_type": resume.file_type,
            "file_size": resume.file_size,
            "is_readable": resume.is_readable,
            "parse_warning": resume.parse_warning,
            "uploaded_at": resume.uploaded_at.isoformat(),
        },
        "analysis": _serialize_analysis(analysis),
    }


@router.get("")
def list_resumes(
    student_id: Optional[int] = None,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    q = db.query(Resume).options(joinedload(Resume.analyses).joinedload(ResumeAnalysis.job_role))
    role = current_user.role.name
    if role != "super_admin":
        q = q.filter(Resume.college_id == current_user.college_id)

    if role == "student":
        st = current_user.student_profile
        if st is None:
            return {"resumes": []}
        q = q.filter(Resume.student_id == st.id)
    elif student_id is not None:
        st = db.query(Student).filter(Student.id == student_id).first()
        if st is None:
            raise HTTPException(status_code=404, detail="Student not found.")
        assert_student_record_access(db, current_user, st)
        q = q.filter(Resume.student_id == st.id)

    resumes = q.order_by(Resume.uploaded_at.desc()).all()
    items = []
    for r in resumes:
        latest = sorted(r.analyses, key=lambda a: a.analyzed_at, reverse=True)[0] if r.analyses else None
        st = db.query(Student).options(joinedload(Student.user)).filter(Student.id == r.student_id).first()
        items.append(
            {
                "id": r.id,
                "student_id": r.student_id,
                "student_name": st.user.full_name if st and st.user else None,
                "enrollment_number": st.enrollment_number if st else None,
                "file_name": r.file_name,
                "file_type": r.file_type,
                "file_size": r.file_size,
                "is_readable": r.is_readable,
                "parse_warning": r.parse_warning,
                "uploaded_at": r.uploaded_at.isoformat(),
                "latest_analysis": _serialize_analysis(latest) if latest else None,
            }
        )
    return {"resumes": items}


@router.post("/{resume_id}/analyze")
def analyze_existing_resume(
    resume_id: int,
    payload: ResumeAnalyzeRequest,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    assert_college_access(current_user, resume.college_id)
    if current_user.role.name == "student" and current_user.student_profile.id != resume.student_id:
        raise HTTPException(status_code=403, detail="Students can only analyze their own resumes.")

    role = None
    if payload.job_role_id is not None:
        role = db.query(JobRole).filter(JobRole.id == payload.job_role_id).first()
        if role is None:
            raise HTTPException(status_code=404, detail="Predefined job role not found.")

    result = analyze_resume_content(resume.extracted_text, resume.is_readable, resume.parse_warning, job_role=role)
    analysis = ResumeAnalysis(
        college_id=resume.college_id,
        resume_id=resume.id,
        student_id=resume.student_id,
        job_role_id=role.id if role else None,
        **result,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    if role:
        analysis.job_role = role
    return {"analysis": _serialize_analysis(analysis)}


@router.get("/{resume_id}/analyses")
def get_resume_analyses(
    resume_id: int,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    assert_college_access(current_user, resume.college_id)
    if current_user.role.name == "student" and current_user.student_profile.id != resume.student_id:
        raise HTTPException(status_code=403, detail="Forbidden.")
    rows = (
        db.query(ResumeAnalysis)
        .options(joinedload(ResumeAnalysis.job_role))
        .filter(ResumeAnalysis.resume_id == resume.id)
        .order_by(ResumeAnalysis.analyzed_at.desc())
        .all()
    )
    return {"analyses": [_serialize_analysis(a) for a in rows]}


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: int,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    assert_college_access(current_user, resume.college_id)
    if current_user.role.name == "student" and current_user.student_profile.id != resume.student_id:
        raise HTTPException(status_code=403, detail="Forbidden.")
    path = resolve_upload_path(resume.file_path)
    return FileResponse(path, filename=resume.file_name)
