from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import log_audit
from app.core.uploads import save_validated_upload
from app.models.tenant import College, CollegeRegistrationRequest, Course, Department
from app.models.user import Student, User
from app.services.notification_service import create_notification

router = APIRouter(tags=["Public"])


@router.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(func.now())
    return {"status": "ok", "service": "CampusIQ API", "database": "connected"}


@router.get("/api/public/stats")
def public_stats(db: Session = Depends(get_db)):
    active_colleges = db.query(func.count(College.id)).filter(College.is_active.is_(True)).scalar() or 0
    total_students = db.query(func.count(Student.id)).scalar() or 0
    total_courses = db.query(func.count(Course.id)).scalar() or 0
    return {
        "active_colleges": int(active_colleges),
        "total_students": int(total_students),
        "total_courses": int(total_courses),
        "modules_enabled": 6,
    }


@router.get("/api/public/colleges")
def list_public_colleges(db: Session = Depends(get_db)):
    colleges = db.query(College).filter(College.is_active.is_(True)).order_by(College.name.asc()).all()
    results = []
    for c in colleges:
        courses = db.query(Course).filter(Course.college_id == c.id).order_by(Course.name.asc()).all()
        depts = db.query(Department).filter(Department.college_id == c.id).order_by(Department.name.asc()).all()
        results.append(
            {
                "id": c.id,
                "name": c.name,
                "code": c.code,
                "college_type": c.college_type,
                "university_affiliation": c.university_affiliation,
                "website": c.website,
                "official_email": c.official_email,
                "contact_number": c.contact_number,
                "address": c.address,
                "departments": [{"id": d.id, "name": d.name, "code": d.code} for d in depts],
                "courses": [
                    {
                        "id": cr.id,
                        "name": cr.name,
                        "code": cr.code,
                        "annual_fee": cr.annual_fee,
                        "duration_semesters": cr.duration_semesters,
                        "intake_capacity": cr.intake_capacity,
                        "eligibility_criteria": cr.eligibility_criteria,
                    }
                    for cr in courses
                ],
            }
        )
    return {"colleges": results}


@router.post("/api/public/college-registrations", status_code=status.HTTP_201_CREATED)
async def submit_college_registration(
    college_name: str = Form(...),
    official_email: str = Form(...),
    institutional_email: str = Form(...),
    contact_number: str = Form(...),
    address: str = Form(...),
    website: Optional[str] = Form(None),
    university_affiliation: str = Form(...),
    registration_details: str = Form(...),
    college_type: str = Form(...),
    principal_name: str = Form(...),
    principal_contact: str = Form(...),
    principal_email: str = Form(...),
    supporting_document: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if college_type not in ("Government", "Private"):
        raise HTTPException(status_code=400, detail="college_type must be 'Government' or 'Private'.")

    existing_college = db.query(College).filter(func.lower(College.name) == college_name.strip().lower()).first()
    if existing_college:
        raise HTTPException(status_code=409, detail="A college with this name is already registered.")

    rel_path, clean_name, _size = await save_validated_upload(
        supporting_document,
        subdir="college_registrations",
        allowed_extensions=["pdf", "docx", "png", "jpg", "jpeg"],
    )

    req = CollegeRegistrationRequest(
        college_name=college_name.strip(),
        official_email=official_email.strip().lower(),
        institutional_email=institutional_email.strip().lower(),
        contact_number=contact_number.strip(),
        address=address.strip(),
        website=website.strip() if website else None,
        university_affiliation=university_affiliation.strip(),
        registration_details=registration_details.strip(),
        college_type=college_type,
        principal_name=principal_name.strip(),
        principal_contact=principal_contact.strip(),
        principal_email=principal_email.strip().lower(),
        supporting_doc_path=rel_path,
        supporting_doc_name=clean_name,
        status="pending",
    )
    db.add(req)
    db.flush()

    log_audit(
        db,
        actor=None,
        event_type="college_registration_submitted",
        description=f"Public registration request submitted for '{req.college_name}' (pending Super Admin review).",
        metadata={"request_id": req.id, "college_type": req.college_type},
    )

    # Notify Super Admin(s)
    from app.models.user import Role

    sa_role = db.query(Role).filter(Role.name == "super_admin").first()
    if sa_role:
        super_admins = db.query(User).filter(User.role_id == sa_role.id, User.is_active.is_(True)).all()
        for sa in super_admins:
            create_notification(
                db,
                user_id=sa.id,
                title="New College Registration Request",
                message=f"{req.college_name} ({req.college_type}) submitted a registration request for review.",
                category="system",
                link="/super-admin/college-requests",
            )

    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "college_name": req.college_name,
        "status": req.status,
        "message": "College registration request submitted successfully and is pending Super Admin approval.",
    }
