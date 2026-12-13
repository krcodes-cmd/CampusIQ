from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.career import InterviewPracticeLog, InterviewQuestion
from app.models.user import User
from app.schemas import InterviewPracticeRequest

router = APIRouter(prefix="/api/interview", tags=["Module 6: AI Interview Preparation Assistant"])


@router.get("/filters")
def get_interview_filters(
    branch: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    all_rows = db.query(InterviewQuestion).all()
    filtered = [q for q in all_rows if (not branch or q.branch == branch)]
    return {
        "branches": sorted({q.branch for q in all_rows}),
        "categories": sorted({q.category for q in filtered}),
        "subjects": sorted({q.subject for q in filtered}),
        "topics": sorted({q.topic for q in filtered}),
        "difficulties": ["Easy", "Medium", "Hard"],
        "job_roles": sorted({q.job_role_title for q in filtered}),
    }


@router.get("/questions")
def list_interview_questions(
    branch: Optional[str] = None,
    category: Optional[str] = None,
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    job_role_title: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(InterviewQuestion)
    if branch:
        q = q.filter(InterviewQuestion.branch == branch)
    if category:
        q = q.filter(InterviewQuestion.category == category)
    if subject:
        q = q.filter(InterviewQuestion.subject == subject)
    if topic:
        q = q.filter(InterviewQuestion.topic == topic)
    if difficulty:
        q = q.filter(InterviewQuestion.difficulty == difficulty)
    if job_role_title:
        q = q.filter(InterviewQuestion.job_role_title == job_role_title)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (InterviewQuestion.question.ilike(like))
            | (InterviewQuestion.topic.ilike(like))
            | (InterviewQuestion.subject.ilike(like))
        )

    total = q.count()
    items = (
        q.order_by(InterviewQuestion.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    practice_map = {}
    if current_user.student_profile:
        logs = (
            db.query(InterviewPracticeLog)
            .filter(InterviewPracticeLog.student_id == current_user.student_profile.id)
            .all()
        )
        practice_map = {lg.question_id: lg for lg in logs}

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "questions": [
            {
                "id": item.id,
                "branch": item.branch,
                "category": item.category,
                "subject": item.subject,
                "topic": item.topic,
                "difficulty": item.difficulty,
                "job_role_title": item.job_role_title,
                "question": item.question,
                "sample_answer": item.sample_answer,
                "key_points": item.key_points,
                "is_practiced": practice_map[item.id].is_practiced if item.id in practice_map else False,
                "is_bookmarked": practice_map[item.id].is_bookmarked if item.id in practice_map else False,
                "confidence_level": practice_map[item.id].confidence_level if item.id in practice_map else 0,
            }
            for item in items
        ],
    }


@router.post("/practice/{question_id}")
def update_practice_log(
    question_id: int,
    payload: InterviewPracticeRequest,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    student = current_user.student_profile
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not found.")
    q = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if q is None:
        raise HTTPException(status_code=404, detail="Interview question not found.")

    log = (
        db.query(InterviewPracticeLog)
        .filter(InterviewPracticeLog.student_id == student.id, InterviewPracticeLog.question_id == question_id)
        .first()
    )
    if log is None:
        log = InterviewPracticeLog(
            college_id=student.college_id,
            student_id=student.id,
            question_id=question_id,
            is_practiced=bool(payload.is_practiced) if payload.is_practiced is not None else False,
            is_bookmarked=bool(payload.is_bookmarked) if payload.is_bookmarked is not None else False,
            confidence_level=payload.confidence_level or 3,
        )
        db.add(log)
    else:
        if payload.is_practiced is not None:
            log.is_practiced = payload.is_practiced
        if payload.is_bookmarked is not None:
            log.is_bookmarked = payload.is_bookmarked
        if payload.confidence_level is not None:
            log.confidence_level = payload.confidence_level

    db.commit()
    return {
        "question_id": question_id,
        "is_practiced": log.is_practiced,
        "is_bookmarked": log.is_bookmarked,
        "confidence_level": log.confidence_level,
    }


@router.get("/progress")
def get_interview_progress(
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    student = current_user.student_profile
    if student is None:
        return {"total_questions": 0, "practiced": 0, "bookmarked": 0}
    total_q = db.query(InterviewQuestion).count()
    logs = db.query(InterviewPracticeLog).filter(InterviewPracticeLog.student_id == student.id).all()
    practiced = sum(1 for lg in logs if lg.is_practiced)
    bookmarked = sum(1 for lg in logs if lg.is_bookmarked)
    return {
        "total_questions": total_q,
        "practiced": practiced,
        "bookmarked": bookmarked,
        "completion_pct": round((practiced / max(total_q, 1)) * 100.0, 1),
    }
