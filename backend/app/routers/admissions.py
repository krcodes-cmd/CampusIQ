from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import assert_college_access, get_current_user, log_activity, log_audit, require_roles
from app.core.uploads import resolve_upload_path, save_validated_upload
from app.models.admission import AdmissionApplication, AdmissionDocument, AdmissionVerification
from app.models.tenant import CollegeAdmissionInfo, Course
from app.models.user import Faculty, Role, User
from app.schemas import (
    AdmissionChatRequest,
    AssignAdmissionRequest,
    FinalAdmissionDecisionRequest,
    VerifyAdmissionRequest,
)
from app.services.admission_ai import answer_admission_query
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api/admissions", tags=["Module 1: AI Admission Assistant"])


@router.post("/chat")
def admission_chatbot(
    payload: AdmissionChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Non-super-admin users can only query their own college's admission assistant
    if current_user.role.name != "super_admin" and payload.college_id != current_user.college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-college admission assistant queries are forbidden.",
        )
    return answer_admission_query(db, college_id=payload.college_id, question=payload.question)


@router.get("/info/{college_id}")
def get_college_admission_info(
    college_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_college_access(current_user, college_id)
    items = (
        db.query(CollegeAdmissionInfo)
        .filter(CollegeAdmissionInfo.college_id == college_id)
        .order_by(CollegeAdmissionInfo.category.asc())
        .all()
    )
    courses = db.query(Course).filter(Course.college_id == college_id).all()
    return {
        "knowledge_base": [
            {"id": i.id, "category": i.category, "title": i.title, "content": i.content} for i in items
        ],
        "courses": [
            {
                "id": c.id,
                "name": c.name,
                "code": c.code,
                "annual_fee": c.annual_fee,
                "duration_semesters": c.duration_semesters,
                "intake_capacity": c.intake_capacity,
                "eligibility_criteria": c.eligibility_criteria,
            }
            for c in courses
        ],
    }


@router.get("/dashboard")
def admission_dashboard(
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty")),
    db: Session = Depends(get_db),
):
    q = db.query(AdmissionApplication)
    if current_user.role.name != "super_admin":
        q = q.filter(AdmissionApplication.college_id == current_user.college_id)
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac:
            q = q.filter(AdmissionApplication.assigned_faculty_id == fac.id)

    apps = q.all()
    counts = {
        "total": len(apps),
        "pending": sum(1 for a in apps if a.status == "pending"),
        "assigned": sum(1 for a in apps if a.status == "assigned"),
        "verified": sum(1 for a in apps if a.status in ("verified", "needs_correction")),
        "approved": sum(1 for a in apps if a.status == "approved"),
        "rejected": sum(1 for a in apps if a.status == "rejected"),
    }
    return {"counts": counts}


@router.post("/applications", status_code=status.HTTP_201_CREATED)
async def submit_admission_application(
    applicant_name: str = Form(...),
    applicant_email: str = Form(...),
    applicant_phone: str = Form(...),
    date_of_birth: str = Form(...),
    gender: str = Form(...),
    address: str = Form(...),
    previous_qualification: str = Form(...),
    previous_institution: str = Form(...),
    previous_percentage: float = Form(...),
    entrance_score: Optional[float] = Form(None),
    course_id: int = Form(...),
    document_type: str = Form(default="Academic Marksheet"),
    document: UploadFile = File(...),
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    course = db.query(Course).filter(Course.id == course_id, Course.college_id == cid).first()
    if course is None:
        raise HTTPException(status_code=404, detail="Selected course does not belong to your college.")

    rel_path, clean_name, size = await save_validated_upload(
        document,
        subdir=f"admissions/college_{cid}",
        allowed_extensions=["pdf", "docx", "png", "jpg", "jpeg"],
    )

    app = AdmissionApplication(
        college_id=cid,
        student_user_id=current_user.id,
        applicant_name=applicant_name.strip(),
        applicant_email=applicant_email.strip().lower(),
        applicant_phone=applicant_phone.strip(),
        date_of_birth=date_of_birth.strip(),
        gender=gender.strip(),
        address=address.strip(),
        previous_qualification=previous_qualification.strip(),
        previous_institution=previous_institution.strip(),
        previous_percentage=previous_percentage,
        entrance_score=entrance_score,
        course_id=course.id,
        status="pending",
    )
    db.add(app)
    db.flush()

    doc = AdmissionDocument(
        college_id=cid,
        application_id=app.id,
        document_type=document_type.strip(),
        file_name=clean_name,
        file_path=rel_path,
        file_size=size,
    )
    db.add(doc)

    # Notify College Admins of this tenant
    ca_role = db.query(Role).filter(Role.name == "college_admin").first()
    if ca_role:
        admins = db.query(User).filter(User.college_id == cid, User.role_id == ca_role.id, User.is_active.is_(True)).all()
        for adm in admins:
            create_notification(
                db,
                user_id=adm.id,
                college_id=cid,
                title="New Admission Application",
                message=f"{app.applicant_name} applied for {course.name}. Assign to faculty for document verification.",
                category="admission",
                link="/admissions/manage",
            )

    log_activity(db, user=current_user, action="submit_admission_application", resource_type="admission", resource_id=app.id)
    db.commit()
    return {"id": app.id, "status": app.status, "message": "Admission application submitted successfully."}


def _serialize_application(app: AdmissionApplication, db: Session) -> dict:
    assigned_name = None
    if app.assigned_faculty_id:
        fac = db.query(Faculty).options(joinedload(Faculty.user)).filter(Faculty.id == app.assigned_faculty_id).first()
        if fac and fac.user:
            assigned_name = fac.user.full_name
    return {
        "id": app.id,
        "college_id": app.college_id,
        "student_user_id": app.student_user_id,
        "applicant_name": app.applicant_name,
        "applicant_email": app.applicant_email,
        "applicant_phone": app.applicant_phone,
        "date_of_birth": app.date_of_birth,
        "gender": app.gender,
        "address": app.address,
        "previous_qualification": app.previous_qualification,
        "previous_institution": app.previous_institution,
        "previous_percentage": app.previous_percentage,
        "entrance_score": app.entrance_score,
        "course_id": app.course_id,
        "course_name": app.course.name if app.course else None,
        "status": app.status,
        "assigned_faculty_id": app.assigned_faculty_id,
        "assigned_faculty_name": assigned_name,
        "final_decision_notes": app.final_decision_notes,
        "final_decision_at": app.final_decision_at.isoformat() if app.final_decision_at else None,
        "created_at": app.created_at.isoformat(),
        "documents": [
            {
                "id": d.id,
                "document_type": d.document_type,
                "file_name": d.file_name,
                "file_size": d.file_size,
                "uploaded_at": d.uploaded_at.isoformat(),
            }
            for d in app.documents
        ],
        "verifications": [
            {
                "id": v.id,
                "faculty_id": v.faculty_id,
                "verification_status": v.verification_status,
                "feedback": v.feedback,
                "verified_at": v.verified_at.isoformat(),
            }
            for v in app.verifications
        ],
    }


@router.get("/applications")
def list_admission_applications(
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "student")),
    db: Session = Depends(get_db),
):
    q = (
        db.query(AdmissionApplication)
        .options(
            joinedload(AdmissionApplication.course),
            joinedload(AdmissionApplication.documents),
            joinedload(AdmissionApplication.verifications),
        )
    )
    role = current_user.role.name
    if role != "super_admin":
        q = q.filter(AdmissionApplication.college_id == current_user.college_id)
    if role == "student":
        q = q.filter(AdmissionApplication.student_user_id == current_user.id)
    elif role == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac is None:
            return {"applications": []}
        q = q.filter(AdmissionApplication.assigned_faculty_id == fac.id)

    if status_filter:
        q = q.filter(AdmissionApplication.status == status_filter)

    apps = q.order_by(AdmissionApplication.created_at.desc()).all()
    return {"applications": [_serialize_application(a, db) for a in apps]}


@router.get("/applications/{app_id}")
def get_admission_application(
    app_id: int,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "student")),
    db: Session = Depends(get_db),
):
    app = (
        db.query(AdmissionApplication)
        .options(
            joinedload(AdmissionApplication.course),
            joinedload(AdmissionApplication.documents),
            joinedload(AdmissionApplication.verifications),
        )
        .filter(AdmissionApplication.id == app_id)
        .first()
    )
    if app is None:
        raise HTTPException(status_code=404, detail="Admission application not found.")
    assert_college_access(current_user, app.college_id)
    if current_user.role.name == "student" and app.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Students can only view their own applications.")
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac is None or app.assigned_faculty_id != fac.id:
            raise HTTPException(status_code=403, detail="Faculty can only view applications assigned to them.")
    return {"application": _serialize_application(app, db)}


@router.get("/documents/{doc_id}")
def download_admission_document(
    doc_id: int,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "student")),
    db: Session = Depends(get_db),
):
    doc = db.query(AdmissionDocument).filter(AdmissionDocument.id == doc_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Admission document not found.")
    assert_college_access(current_user, doc.college_id)
    app = db.query(AdmissionApplication).filter(AdmissionApplication.id == doc.application_id).first()
    if current_user.role.name == "student" and app and app.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Forbidden.")
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac is None or (app and app.assigned_faculty_id != fac.id):
            raise HTTPException(status_code=403, detail="Forbidden.")
    path = resolve_upload_path(doc.file_path)
    return FileResponse(path, filename=doc.file_name)


@router.post("/applications/{app_id}/assign")
def assign_admission_to_faculty(
    app_id: int,
    payload: AssignAdmissionRequest,
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    app = db.query(AdmissionApplication).filter(AdmissionApplication.id == app_id).first()
    if app is None:
        raise HTTPException(status_code=404, detail="Admission application not found.")
    assert_college_access(current_user, app.college_id)

    fac = db.query(Faculty).filter(Faculty.id == payload.faculty_id).first()
    if fac is None:
        raise HTTPException(status_code=404, detail="Faculty member not found.")
    assert_college_access(current_user, fac.college_id)

    app.assigned_faculty_id = fac.id
    if app.status in ("pending", "needs_correction"):
        app.status = "assigned"

    create_notification(
        db,
        user_id=fac.user_id,
        college_id=app.college_id,
        title="Admission Document Verification Assigned",
        message=f"Application #{app.id} ({app.applicant_name}) has been assigned to you for document verification.",
        category="admission",
        link="/admissions/manage",
    )
    if app.student_user_id:
        create_notification(
            db,
            user_id=app.student_user_id,
            college_id=app.college_id,
            title="Application Assigned for Verification",
            message=f"Your admission application #{app.id} is now under faculty document verification.",
            category="admission",
            link="/admissions/assistant",
        )
    log_activity(db, user=current_user, action="assign_admission", resource_type="admission", resource_id=app.id)
    db.commit()
    return {"message": "Application assigned to faculty for verification.", "status": app.status}


@router.post("/applications/{app_id}/verify")
def faculty_verify_admission(
    app_id: int,
    payload: VerifyAdmissionRequest,
    current_user: User = Depends(require_roles("faculty")),
    db: Session = Depends(get_db),
):
    """Faculty verifies documents and provides feedback, but CANNOT approve or reject the final admission."""
    app = db.query(AdmissionApplication).filter(AdmissionApplication.id == app_id).first()
    if app is None:
        raise HTTPException(status_code=404, detail="Admission application not found.")
    assert_college_access(current_user, app.college_id)

    fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
    if fac is None or app.assigned_faculty_id != fac.id:
        raise HTTPException(status_code=403, detail="You can only verify applications assigned to you.")
    if app.status in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Final admission decision has already been made.")

    verif = AdmissionVerification(
        college_id=app.college_id,
        application_id=app.id,
        faculty_id=fac.id,
        verification_status=payload.verification_status,
        feedback=payload.feedback.strip(),
    )
    db.add(verif)

    app.status = "verified" if payload.verification_status == "verified" else "needs_correction"

    # Notify College Admins
    ca_role = db.query(Role).filter(Role.name == "college_admin").first()
    if ca_role:
        admins = (
            db.query(User)
            .filter(User.college_id == app.college_id, User.role_id == ca_role.id, User.is_active.is_(True))
            .all()
        )
        for adm in admins:
            create_notification(
                db,
                user_id=adm.id,
                college_id=app.college_id,
                title="Document Verification Submitted",
                message=f"Faculty verification for {app.applicant_name} (#{app.id}) completed: {payload.verification_status}. Ready for final decision.",
                category="admission",
                link="/admissions/manage",
            )

    if app.student_user_id:
        create_notification(
            db,
            user_id=app.student_user_id,
            college_id=app.college_id,
            title="Admission Verification Update",
            message=f"Faculty verification feedback on application #{app.id}: {payload.verification_status}.",
            category="admission",
            link="/admissions/assistant",
        )

    log_activity(db, user=current_user, action="verify_admission_docs", resource_type="admission", resource_id=app.id)
    db.commit()
    return {"message": "Verification feedback recorded.", "status": app.status}


@router.post("/applications/{app_id}/decision")
def college_admin_final_decision(
    app_id: int,
    payload: FinalAdmissionDecisionRequest,
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    """Only College Admin can make the final approval or rejection decision."""
    app = db.query(AdmissionApplication).filter(AdmissionApplication.id == app_id).first()
    if app is None:
        raise HTTPException(status_code=404, detail="Admission application not found.")
    assert_college_access(current_user, app.college_id)

    app.status = payload.decision
    app.final_decision_by = current_user.id
    app.final_decision_notes = payload.notes
    app.final_decision_at = datetime.now(timezone.utc)

    if app.student_user_id:
        create_notification(
            db,
            user_id=app.student_user_id,
            college_id=app.college_id,
            title=f"Admission Application {payload.decision.title()}",
            message=(
                f"Your admission application #{app.id} has been {payload.decision}. "
                f"{payload.notes or ''}"
            ).strip(),
            category="admission",
            link="/admissions/assistant",
        )

    log_audit(
        db,
        actor=current_user,
        event_type=f"admission_final_{payload.decision}",
        description=f"College Admin {payload.decision} admission application #{app.id} ({app.applicant_name}).",
        college_id=app.college_id,
    )
    db.commit()
    return {"message": f"Admission application {payload.decision}.", "status": app.status}
