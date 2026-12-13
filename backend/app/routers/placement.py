from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import get_current_user, log_activity, require_roles
from app.models.career import CareerRecommendation, PlacementDrive, ResumeAnalysis
from app.models.user import Student, User
from app.schemas import PlacementDriveCreateRequest
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api/placement", tags=["Placement Officer"])


@router.get("/dashboard")
def placement_dashboard(
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    st_q = db.query(Student).options(joinedload(Student.user), joinedload(Student.department))
    if current_user.role.name != "super_admin":
        st_q = st_q.filter(Student.college_id == cid)
    students = st_q.all()

    analyses = (
        db.query(ResumeAnalysis)
        .filter(ResumeAnalysis.college_id == cid if current_user.role.name != "super_admin" else True)
        .order_by(ResumeAnalysis.analyzed_at.desc())
        .all()
    )
    latest_by_student = {}
    for a in analyses:
        if a.student_id not in latest_by_student:
            latest_by_student[a.student_id] = a

    ats_scores = [a.ats_score for a in latest_by_student.values()]
    avg_ats = round(sum(ats_scores) / max(len(ats_scores), 1), 1) if ats_scores else 0.0
    ready_count = sum(1 for st in students if st.cgpa >= 7.0 and st.previous_backlogs == 0)
    placed_count = sum(1 for st in students if st.placement_status == "placed")

    skill_counter: Counter[str] = Counter()
    for st in students:
        for sk in (st.skills or []):
            name = sk.get("name") if isinstance(sk, dict) else str(sk)
            if name:
                skill_counter[name] += 1

    top_skills = [{"skill": k, "count": v} for k, v in skill_counter.most_common(10)]

    drives_q = db.query(PlacementDrive)
    if current_user.role.name != "super_admin":
        drives_q = drives_q.filter(PlacementDrive.college_id == cid)
    drives = drives_q.order_by(PlacementDrive.drive_date.asc()).all()

    return {
        "stats": {
            "total_students": len(students),
            "placement_ready_students": ready_count,
            "placed_students": placed_count,
            "resumes_analyzed": len(latest_by_student),
            "average_ats_score": avg_ats,
            "active_drives": len([d for d in drives if d.status != "completed"]),
        },
        "top_student_skills": top_skills,
        "drives": [
            {
                "id": d.id,
                "company_name": d.company_name,
                "job_role_title": d.job_role_title,
                "package_lpa": d.package_lpa,
                "min_cgpa": d.min_cgpa,
                "eligible_branches": d.eligible_branches,
                "drive_date": d.drive_date.isoformat(),
                "application_deadline": d.application_deadline.isoformat(),
                "status": d.status,
            }
            for d in drives
        ],
    }


@router.get("/profiles")
def placement_student_profiles(
    current_user: User = Depends(require_roles("super_admin", "college_admin", "placement_officer")),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(joinedload(Student.user), joinedload(Student.department), joinedload(Student.course))
    if current_user.role.name != "super_admin":
        q = q.filter(Student.college_id == current_user.college_id)
    students = q.order_by(Student.cgpa.desc()).all()

    profiles = []
    for st in students:
        latest_resume = (
            db.query(ResumeAnalysis)
            .options(joinedload(ResumeAnalysis.job_role))
            .filter(ResumeAnalysis.student_id == st.id)
            .order_by(ResumeAnalysis.analyzed_at.desc())
            .first()
        )
        top_career = (
            db.query(CareerRecommendation)
            .options(joinedload(CareerRecommendation.job_role))
            .filter(CareerRecommendation.student_id == st.id)
            .order_by(CareerRecommendation.match_score.desc())
            .first()
        )
        profiles.append(
            {
                "student_id": st.id,
                "full_name": st.user.full_name,
                "email": st.user.email,
                "enrollment_number": st.enrollment_number,
                "department": st.department.code if st.department else None,
                "course": st.course.name if st.course else None,
                "cgpa": st.cgpa,
                "attendance_percentage": st.attendance_percentage,
                "previous_backlogs": st.previous_backlogs,
                "placement_status": st.placement_status,
                "skills": st.skills,
                "latest_resume_id": latest_resume.resume_id if latest_resume else None,
                "ats_score": latest_resume.ats_score if latest_resume else None,
                "target_role": latest_resume.job_role.title if (latest_resume and latest_resume.job_role) else None,
                "top_career_recommendation": top_career.job_role.title if (top_career and top_career.job_role) else None,
                "career_match_score": top_career.match_score if top_career else None,
                "readiness": (
                    "Ready"
                    if st.cgpa >= 7.0 and st.previous_backlogs == 0 and (latest_resume and latest_resume.ats_score >= 65)
                    else ("Moderate" if st.cgpa >= 6.0 and st.previous_backlogs <= 1 else "Needs Support")
                ),
            }
        )
    return {"profiles": profiles}


@router.get("/drives")
def list_placement_drives(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PlacementDrive)
    if current_user.role.name != "super_admin":
        q = q.filter(PlacementDrive.college_id == current_user.college_id)
    drives = q.order_by(PlacementDrive.drive_date.asc()).all()
    return {
        "drives": [
            {
                "id": d.id,
                "company_name": d.company_name,
                "job_role_title": d.job_role_title,
                "package_lpa": d.package_lpa,
                "min_cgpa": d.min_cgpa,
                "eligible_branches": d.eligible_branches,
                "drive_date": d.drive_date.isoformat(),
                "application_deadline": d.application_deadline.isoformat(),
                "description": d.description,
                "status": d.status,
            }
            for d in drives
        ]
    }


@router.post("/drives", status_code=status.HTTP_201_CREATED)
def create_placement_drive(
    payload: PlacementDriveCreateRequest,
    current_user: User = Depends(require_roles("placement_officer", "college_admin")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    drive = PlacementDrive(
        college_id=cid,
        company_name=payload.company_name.strip(),
        job_role_title=payload.job_role_title.strip(),
        package_lpa=payload.package_lpa,
        min_cgpa=payload.min_cgpa,
        eligible_branches=payload.eligible_branches,
        drive_date=payload.drive_date,
        application_deadline=payload.application_deadline,
        description=payload.description.strip(),
        status=payload.status,
        created_by=current_user.id,
    )
    db.add(drive)
    db.flush()

    eligible_students = db.query(Student).filter(Student.college_id == cid, Student.cgpa >= payload.min_cgpa).all()
    for st in eligible_students:
        create_notification(
            db,
            user_id=st.user_id,
            college_id=cid,
            title=f"Placement Drive: {drive.company_name}",
            message=f"{drive.company_name} is hiring for {drive.job_role_title} ({drive.package_lpa} LPA). Deadline: {drive.application_deadline}.",
            category="placement",
            link="/placement/drives",
        )

    log_activity(db, user=current_user, action="create_placement_drive", resource_type="placement_drive", resource_id=drive.id)
    db.commit()
    return {"id": drive.id, "message": "Placement drive published and eligible students notified."}
