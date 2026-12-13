from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import log_activity, log_audit, require_roles
from app.core.security import hash_password
from app.core.uploads import resolve_upload_path
from app.models.admission import AdmissionApplication
from app.models.system import ActivityLog, AuditLog, PerformancePrediction, SystemConfig
from app.models.tenant import College, CollegeRegistrationRequest, Course, Department
from app.models.user import Faculty, PlacementOfficer, Role, Student, User
from app.schemas import (
    AdminResetPasswordRequest,
    CollegeReviewRequest,
    CollegeUpdateRequest,
    CreateUserRequest,
    SystemConfigRequest,
    UpdateUserRequest,
)
from app.services.notification_service import create_notification

router = APIRouter(
    prefix="/api/super-admin",
    tags=["Super Admin"],
    dependencies=[Depends(require_roles("super_admin"))],
)


@router.get("/dashboard")
def super_admin_dashboard(db: Session = Depends(get_db)):
    total_colleges = db.query(func.count(College.id)).scalar() or 0
    active_colleges = db.query(func.count(College.id)).filter(College.is_active.is_(True)).scalar() or 0
    pending_requests = (
        db.query(func.count(CollegeRegistrationRequest.id))
        .filter(CollegeRegistrationRequest.status == "pending")
        .scalar()
        or 0
    )
    approved_requests = (
        db.query(func.count(CollegeRegistrationRequest.id))
        .filter(CollegeRegistrationRequest.status == "approved")
        .scalar()
        or 0
    )

    roles_map = {r.name: r.id for r in db.query(Role).all()}
    total_students = db.query(func.count(User.id)).filter(User.role_id == roles_map.get("student")).scalar() or 0
    total_faculty = db.query(func.count(User.id)).filter(User.role_id == roles_map.get("faculty")).scalar() or 0
    total_pos = (
        db.query(func.count(User.id)).filter(User.role_id == roles_map.get("placement_officer")).scalar() or 0
    )
    total_college_admins = (
        db.query(func.count(User.id)).filter(User.role_id == roles_map.get("college_admin")).scalar() or 0
    )

    colleges = db.query(College).order_by(College.id.asc()).all()
    college_comparison = []
    for c in colleges:
        st_count = db.query(func.count(Student.id)).filter(Student.college_id == c.id).scalar() or 0
        fac_count = db.query(func.count(Faculty.id)).filter(Faculty.college_id == c.id).scalar() or 0
        avg_cgpa = db.query(func.avg(Student.cgpa)).filter(Student.college_id == c.id).scalar() or 0.0
        avg_att = db.query(func.avg(Student.attendance_percentage)).filter(Student.college_id == c.id).scalar() or 0.0
        adm_count = db.query(func.count(AdmissionApplication.id)).filter(AdmissionApplication.college_id == c.id).scalar() or 0
        high_risk = (
            db.query(func.count(PerformancePrediction.id))
            .filter(PerformancePrediction.college_id == c.id, PerformancePrediction.overall_risk_level == "High")
            .scalar()
            or 0
        )
        college_comparison.append(
            {
                "college_id": c.id,
                "name": c.name,
                "code": c.code,
                "college_type": c.college_type,
                "is_active": c.is_active,
                "students": int(st_count),
                "faculty": int(fac_count),
                "avg_cgpa": round(float(avg_cgpa), 2),
                "avg_attendance": round(float(avg_att), 1),
                "applications": int(adm_count),
                "high_risk_predictions": int(high_risk),
            }
        )

    recent_audit = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(10).all()

    return {
        "stats": {
            "total_colleges": int(total_colleges),
            "active_colleges": int(active_colleges),
            "pending_college_requests": int(pending_requests),
            "approved_colleges": int(approved_requests or active_colleges),
            "total_students": int(total_students),
            "total_faculty": int(total_faculty),
            "total_placement_officers": int(total_pos),
            "total_college_admins": int(total_college_admins),
        },
        "college_comparison": college_comparison,
        "recent_audit_logs": [
            {
                "id": a.id,
                "event_type": a.event_type,
                "severity": a.severity,
                "description": a.description,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audit
        ],
    }


@router.get("/college-requests")
def list_college_requests(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    q = db.query(CollegeRegistrationRequest)
    if status_filter:
        q = q.filter(CollegeRegistrationRequest.status == status_filter)
    rows = q.order_by(CollegeRegistrationRequest.created_at.desc()).all()
    return {
        "requests": [
            {
                "id": r.id,
                "college_name": r.college_name,
                "official_email": r.official_email,
                "institutional_email": r.institutional_email,
                "contact_number": r.contact_number,
                "address": r.address,
                "website": r.website,
                "university_affiliation": r.university_affiliation,
                "registration_details": r.registration_details,
                "college_type": r.college_type,
                "principal_name": r.principal_name,
                "principal_contact": r.principal_contact,
                "principal_email": r.principal_email,
                "supporting_doc_name": r.supporting_doc_name,
                "status": r.status,
                "review_notes": r.review_notes,
                "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
                "approved_college_id": r.approved_college_id,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/college-requests/{request_id}/document")
def download_request_document(request_id: int, db: Session = Depends(get_db)):
    req = db.query(CollegeRegistrationRequest).filter(CollegeRegistrationRequest.id == request_id).first()
    if req is None or not req.supporting_doc_path:
        raise HTTPException(status_code=404, detail="Supporting document not found.")
    path = resolve_upload_path(req.supporting_doc_path)
    return FileResponse(path, filename=req.supporting_doc_name or path.name)


@router.post("/college-requests/{request_id}/review")
def review_college_request(
    request_id: int,
    payload: CollegeReviewRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    req = db.query(CollegeRegistrationRequest).filter(CollegeRegistrationRequest.id == request_id).first()
    if req is None:
        raise HTTPException(status_code=404, detail="Registration request not found.")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail=f"Request has already been {req.status}.")

    now = datetime.now(timezone.utc)
    req.status = payload.decision
    req.review_notes = payload.review_notes
    req.reviewed_by = current_user.id
    req.reviewed_at = now

    created_college_id = None
    if payload.decision == "approved":
        base_code = payload.college_code or "".join(w[0] for w in re.findall(r"[A-Za-z]+", req.college_name)[:4]).upper()
        code = (base_code or "CLG")[:12]
        suffix = 1
        while db.query(College).filter(College.code == code).first() is not None:
            code = f"{(base_code or 'CLG')[:9]}{suffix}"
            suffix += 1

        college = College(
            name=req.college_name,
            code=code,
            official_email=req.official_email,
            contact_number=req.contact_number,
            address=req.address,
            website=req.website,
            university_affiliation=req.university_affiliation,
            registration_number=req.registration_details,
            college_type=req.college_type,
            principal_name=req.principal_name,
            principal_email=req.principal_email,
            is_active=True,
            approved_at=now,
        )
        db.add(college)
        db.flush()
        req.approved_college_id = college.id
        created_college_id = college.id

        # Seed default Engineering Departments so Super Admin can immediately provision College Admin & users
        for d_name, d_code in [
            ("Computer Science & Engineering", "CSE"),
            ("Electronics & Communication Engineering", "ECE"),
            ("Mechanical Engineering", "ME"),
        ]:
            db.add(Department(college_id=college.id, name=d_name, code=d_code, head_name=req.principal_name))

    log_audit(
        db,
        actor=current_user,
        event_type=f"college_request_{payload.decision}",
        severity="info" if payload.decision == "approved" else "warning",
        description=f"Super Admin {payload.decision} registration request for '{req.college_name}'.",
        college_id=created_college_id,
        metadata={"request_id": req.id, "notes": payload.review_notes},
    )
    db.commit()
    return {
        "message": f"College registration request {payload.decision}.",
        "status": req.status,
        "approved_college_id": created_college_id,
    }


@router.get("/colleges")
def list_colleges(db: Session = Depends(get_db)):
    colleges = db.query(College).order_by(College.id.asc()).all()
    items = []
    for c in colleges:
        depts = db.query(Department).filter(Department.college_id == c.id).all()
        courses = db.query(Course).filter(Course.college_id == c.id).all()
        users_count = db.query(func.count(User.id)).filter(User.college_id == c.id).scalar() or 0
        items.append(
            {
                "id": c.id,
                "name": c.name,
                "code": c.code,
                "official_email": c.official_email,
                "contact_number": c.contact_number,
                "address": c.address,
                "website": c.website,
                "university_affiliation": c.university_affiliation,
                "registration_number": c.registration_number,
                "college_type": c.college_type,
                "principal_name": c.principal_name,
                "principal_email": c.principal_email,
                "is_active": c.is_active,
                "approved_at": c.approved_at.isoformat() if c.approved_at else None,
                "users_count": int(users_count),
                "departments": [{"id": d.id, "name": d.name, "code": d.code} for d in depts],
                "courses": [{"id": cr.id, "name": cr.name, "code": cr.code, "department_id": cr.department_id} for cr in courses],
            }
        )
    return {"colleges": items}


@router.patch("/colleges/{college_id}")
def update_college(
    college_id: int,
    payload: CollegeUpdateRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    college = db.query(College).filter(College.id == college_id).first()
    if college is None:
        raise HTTPException(status_code=404, detail="College not found.")
    for field in ("name", "contact_number", "address", "website", "principal_name", "principal_email", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(college, field, val)
    log_audit(
        db,
        actor=current_user,
        event_type="college_updated",
        description=f"Updated college '{college.name}' (active={college.is_active}).",
        college_id=college.id,
    )
    db.commit()
    return {"message": "College updated successfully.", "is_active": college.is_active}


@router.get("/users")
def list_all_users(
    college_id: Optional[int] = None,
    role: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(User).options(joinedload(User.role), joinedload(User.college))
    if college_id is not None:
        q = q.filter(User.college_id == college_id)
    if role:
        role_row = db.query(Role).filter(Role.name == role).first()
        if role_row:
            q = q.filter(User.role_id == role_row.id)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((User.full_name.ilike(like)) | (User.email.ilike(like)))

    users = q.order_by(User.id.desc()).all()
    return {
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "phone": u.phone,
                "role": u.role.name,
                "college_id": u.college_id,
                "college_name": u.college.name if u.college else "Platform",
                "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user_account(
    payload: CreateUserRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    email_l = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_l).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    college = db.query(College).filter(College.id == payload.college_id).first()
    if college is None or not college.is_active:
        raise HTTPException(status_code=400, detail="Target college must exist and be active before creating accounts.")

    role_row = db.query(Role).filter(Role.name == payload.role).first()
    if role_row is None:
        raise HTTPException(status_code=400, detail="Invalid role specified.")

    user = User(
        email=email_l,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        role_id=role_row.id,
        college_id=college.id,
        is_active=True,
        created_by=current_user.id,
    )
    db.add(user)
    db.flush()

    if payload.role in ("student", "faculty"):
        dept = None
        if payload.department_id:
            dept = (
                db.query(Department)
                .filter(Department.id == payload.department_id, Department.college_id == college.id)
                .first()
            )
        if dept is None:
            dept = db.query(Department).filter(Department.college_id == college.id).first()
        if dept is None:
            dept = Department(college_id=college.id, name="Computer Science & Engineering", code="CSE")
            db.add(dept)
            db.flush()

        if payload.role == "student":
            course = None
            if payload.course_id:
                course = db.query(Course).filter(Course.id == payload.course_id, Course.college_id == college.id).first()
            if course is None:
                course = db.query(Course).filter(Course.college_id == college.id).first()
            if course is None:
                course = Course(
                    college_id=college.id,
                    department_id=dept.id,
                    name="B.Tech Computer Science & Engineering",
                    code="BTCSE",
                    duration_semesters=8,
                    annual_fee=95000.0,
                    intake_capacity=120,
                    eligibility_criteria="10+2 Physics, Chemistry, Mathematics with minimum 60%",
                )
                db.add(course)
                db.flush()
            enroll_no = payload.enrollment_number or f"{college.code}-{payload.admission_year}-{user.id:04d}"
            db.add(
                Student(
                    user_id=user.id,
                    college_id=college.id,
                    department_id=dept.id,
                    course_id=course.id,
                    enrollment_number=enroll_no,
                    current_semester=payload.current_semester or 1,
                    admission_year=payload.admission_year or 2024,
                )
            )
        else:
            emp_id = payload.employee_id or f"{college.code}-FAC-{user.id:04d}"
            db.add(
                Faculty(
                    user_id=user.id,
                    college_id=college.id,
                    department_id=dept.id,
                    employee_id=emp_id,
                    designation=payload.designation or "Assistant Professor",
                    specialization=payload.specialization,
                )
            )
    elif payload.role == "placement_officer":
        emp_id = payload.employee_id or f"{college.code}-TPO-{user.id:04d}"
        db.add(
            PlacementOfficer(
                user_id=user.id,
                college_id=college.id,
                employee_id=emp_id,
                designation=payload.designation or "Training & Placement Officer",
                office_contact=payload.phone,
            )
        )

    create_notification(
        db,
        user_id=user.id,
        college_id=college.id,
        title="Welcome to CampusIQ",
        message=f"Your {payload.role.replace('_', ' ').title()} account for {college.name} is active.",
        category="system",
    )
    log_audit(
        db,
        actor=current_user,
        event_type="user_created",
        description=f"Super Admin created {payload.role} account '{user.email}' for '{college.name}'.",
        college_id=college.id,
        metadata={"created_user_id": user.id, "role": payload.role},
    )
    db.commit()
    return {"id": user.id, "email": user.email, "role": payload.role, "college_id": college.id}


@router.patch("/users/{user_id}")
def update_user_account(
    user_id: int,
    payload: UpdateUserRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Super Admin cannot deactivate their own account.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active

    log_audit(
        db,
        actor=current_user,
        event_type="user_updated",
        severity="warning" if payload.is_active is False else "info",
        description=f"Updated user {user.email} (active={user.is_active}).",
        college_id=user.college_id,
    )
    db.commit()
    return {"message": "User updated successfully.", "is_active": user.is_active}


@router.post("/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: int,
    payload: AdminResetPasswordRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    user.password_hash = hash_password(payload.new_password)
    log_audit(
        db,
        actor=current_user,
        event_type="admin_password_reset",
        severity="warning",
        description=f"Super Admin reset password for {user.email}.",
        college_id=user.college_id,
    )
    db.commit()
    return {"message": f"Password updated for {user.email}."}


@router.get("/logs")
def get_platform_logs(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    audit_rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    activity_rows = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return {
        "audit_logs": [
            {
                "id": a.id,
                "college_id": a.college_id,
                "actor_id": a.actor_id,
                "event_type": a.event_type,
                "severity": a.severity,
                "description": a.description,
                "metadata": a.metadata_json,
                "created_at": a.created_at.isoformat(),
            }
            for a in audit_rows
        ],
        "activity_logs": [
            {
                "id": act.id,
                "college_id": act.college_id,
                "user_id": act.user_id,
                "action": act.action,
                "resource_type": act.resource_type,
                "resource_id": act.resource_id,
                "ip_address": act.ip_address,
                "created_at": act.created_at.isoformat(),
            }
            for act in activity_rows
        ],
    }


@router.get("/config")
def get_system_config(db: Session = Depends(get_db)):
    configs = db.query(SystemConfig).order_by(SystemConfig.key.asc()).all()
    return {
        "configs": [
            {
                "id": c.id,
                "key": c.key,
                "value": c.value,
                "description": c.description,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in configs
        ]
    }


@router.put("/config")
def upsert_system_config(
    payload: SystemConfigRequest,
    current_user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    cfg = db.query(SystemConfig).filter(SystemConfig.key == payload.key.strip()).first()
    if cfg is None:
        cfg = SystemConfig(
            key=payload.key.strip(),
            value=payload.value,
            description=payload.description,
            updated_by=current_user.id,
        )
        db.add(cfg)
    else:
        cfg.value = payload.value
        if payload.description is not None:
            cfg.description = payload.description
        cfg.updated_by = current_user.id

    log_audit(
        db,
        actor=current_user,
        event_type="system_config_updated",
        description=f"Updated system config '{cfg.key}'.",
    )
    db.commit()
    return {"message": f"Configuration '{cfg.key}' saved."}
