from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import assert_college_access, log_activity, require_roles
from app.models.admission import AdmissionApplication
from app.models.career import PlacementDrive, ResumeAnalysis
from app.models.system import PerformancePrediction
from app.models.tenant import College, CollegeAdmissionInfo, Course, Department, Subject
from app.models.user import Faculty, FacultyStudentAssignment, PlacementOfficer, Student, User
from app.schemas import AdmissionInfoCreateRequest, AssignFacultyStudentRequest

router = APIRouter(prefix="/api/college-admin", tags=["College Admin"])


@router.get("/dashboard")
def college_admin_dashboard(
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    college = db.query(College).filter(College.id == cid).first()

    total_students = db.query(func.count(Student.id)).filter(Student.college_id == cid).scalar() or 0
    total_faculty = db.query(func.count(Faculty.id)).filter(Faculty.college_id == cid).scalar() or 0
    total_pos = db.query(func.count(PlacementOfficer.id)).filter(PlacementOfficer.college_id == cid).scalar() or 0

    adm_total = db.query(func.count(AdmissionApplication.id)).filter(AdmissionApplication.college_id == cid).scalar() or 0
    adm_pending_verif = (
        db.query(func.count(AdmissionApplication.id))
        .filter(AdmissionApplication.college_id == cid, AdmissionApplication.status.in_(["pending", "assigned"]))
        .scalar()
        or 0
    )
    adm_approved = (
        db.query(func.count(AdmissionApplication.id))
        .filter(AdmissionApplication.college_id == cid, AdmissionApplication.status == "approved")
        .scalar()
        or 0
    )
    adm_rejected = (
        db.query(func.count(AdmissionApplication.id))
        .filter(AdmissionApplication.college_id == cid, AdmissionApplication.status == "rejected")
        .scalar()
        or 0
    )

    avg_att = db.query(func.avg(Student.attendance_percentage)).filter(Student.college_id == cid).scalar() or 0.0
    avg_cgpa = db.query(func.avg(Student.cgpa)).filter(Student.college_id == cid).scalar() or 0.0
    low_att_count = (
        db.query(func.count(Student.id))
        .filter(Student.college_id == cid, Student.attendance_percentage < 75.0)
        .scalar()
        or 0
    )

    high_risk = (
        db.query(func.count(PerformancePrediction.id))
        .filter(PerformancePrediction.college_id == cid, PerformancePrediction.overall_risk_level == "High")
        .scalar()
        or 0
    )

    drives_count = db.query(func.count(PlacementDrive.id)).filter(PlacementDrive.college_id == cid).scalar() or 0
    placed_count = (
        db.query(func.count(Student.id))
        .filter(Student.college_id == cid, Student.placement_status == "placed")
        .scalar()
        or 0
    )
    avg_ats = db.query(func.avg(ResumeAnalysis.ats_score)).filter(ResumeAnalysis.college_id == cid).scalar() or 0.0

    # Department-wise academic summary
    depts = db.query(Department).filter(Department.college_id == cid).all()
    dept_stats = []
    for d in depts:
        st_q = db.query(Student).filter(Student.college_id == cid, Student.department_id == d.id)
        cnt = st_q.count()
        d_cgpa = db.query(func.avg(Student.cgpa)).filter(Student.college_id == cid, Student.department_id == d.id).scalar() or 0.0
        d_att = (
            db.query(func.avg(Student.attendance_percentage))
            .filter(Student.college_id == cid, Student.department_id == d.id)
            .scalar()
            or 0.0
        )
        dept_stats.append(
            {
                "department": d.code,
                "name": d.name,
                "students": cnt,
                "avg_cgpa": round(float(d_cgpa), 2),
                "avg_attendance": round(float(d_att), 1),
            }
        )

    return {
        "college": {
            "id": college.id,
            "name": college.name,
            "code": college.code,
            "college_type": college.college_type,
            "university_affiliation": college.university_affiliation,
            "official_email": college.official_email,
            "principal_name": college.principal_name,
        },
        "stats": {
            "total_students": int(total_students),
            "total_faculty": int(total_faculty),
            "total_placement_officers": int(total_pos),
            "admission_applications": int(adm_total),
            "pending_document_verification": int(adm_pending_verif),
            "approved_admissions": int(adm_approved),
            "rejected_admissions": int(adm_rejected),
            "average_attendance": round(float(avg_att), 1),
            "average_cgpa": round(float(avg_cgpa), 2),
            "low_attendance_alerts": int(low_att_count),
            "high_risk_alerts": int(high_risk),
            "placement_drives": int(drives_count),
            "placed_students": int(placed_count),
            "avg_resume_ats": round(float(avg_ats), 1),
        },
        "department_overview": dept_stats,
    }


@router.get("/overview")
def college_overview(
    current_user: User = Depends(require_roles("college_admin", "faculty", "placement_officer", "student")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    college = db.query(College).filter(College.id == cid).first()
    depts = db.query(Department).filter(Department.college_id == cid).order_by(Department.name.asc()).all()
    courses = db.query(Course).filter(Course.college_id == cid).order_by(Course.name.asc()).all()
    subjects = db.query(Subject).filter(Subject.college_id == cid).order_by(Subject.semester_number.asc(), Subject.code.asc()).all()
    faculty_rows = (
        db.query(Faculty)
        .options(joinedload(Faculty.user), joinedload(Faculty.department))
        .filter(Faculty.college_id == cid)
        .all()
    )
    return {
        "college": {
            "id": college.id,
            "name": college.name,
            "code": college.code,
            "official_email": college.official_email,
            "contact_number": college.contact_number,
            "address": college.address,
            "website": college.website,
            "university_affiliation": college.university_affiliation,
            "registration_number": college.registration_number,
            "college_type": college.college_type,
            "principal_name": college.principal_name,
            "principal_email": college.principal_email,
        },
        "departments": [{"id": d.id, "name": d.name, "code": d.code, "head_name": d.head_name} for d in depts],
        "courses": [
            {
                "id": cr.id,
                "department_id": cr.department_id,
                "name": cr.name,
                "code": cr.code,
                "duration_semesters": cr.duration_semesters,
                "annual_fee": cr.annual_fee,
                "intake_capacity": cr.intake_capacity,
                "eligibility_criteria": cr.eligibility_criteria,
            }
            for cr in courses
        ],
        "subjects": [
            {
                "id": s.id,
                "course_id": s.course_id,
                "semester_number": s.semester_number,
                "code": s.code,
                "name": s.name,
                "credits": s.credits,
                "max_internal_marks": s.max_internal_marks,
                "max_external_marks": s.max_external_marks,
            }
            for s in subjects
        ],
        "faculty": [
            {
                "id": f.id,
                "user_id": f.user_id,
                "full_name": f.user.full_name,
                "email": f.user.email,
                "employee_id": f.employee_id,
                "designation": f.designation,
                "department_name": f.department.name if f.department else None,
            }
            for f in faculty_rows
        ],
    }


@router.post("/assign-faculty-student", status_code=status.HTTP_201_CREATED)
def assign_faculty_to_student(
    payload: AssignFacultyStudentRequest,
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    fac = db.query(Faculty).filter(Faculty.id == payload.faculty_id).first()
    stu = db.query(Student).filter(Student.id == payload.student_id).first()
    if fac is None or stu is None:
        raise HTTPException(status_code=404, detail="Faculty or Student not found.")
    assert_college_access(current_user, fac.college_id)
    assert_college_access(current_user, stu.college_id)

    existing = (
        db.query(FacultyStudentAssignment)
        .filter(FacultyStudentAssignment.faculty_id == fac.id, FacultyStudentAssignment.student_id == stu.id)
        .first()
    )
    if existing:
        return {"message": "Student is already assigned to this faculty member."}

    db.add(FacultyStudentAssignment(college_id=current_user.college_id, faculty_id=fac.id, student_id=stu.id))
    log_activity(
        db,
        user=current_user,
        action="assign_faculty_student",
        resource_type="faculty_student_assignment",
        details={"faculty_id": fac.id, "student_id": stu.id},
    )
    db.commit()
    return {"message": "Student assigned to faculty successfully."}


@router.get("/admission-info")
def list_own_admission_info(
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    items = (
        db.query(CollegeAdmissionInfo)
        .filter(CollegeAdmissionInfo.college_id == current_user.college_id)
        .order_by(CollegeAdmissionInfo.category.asc(), CollegeAdmissionInfo.id.asc())
        .all()
    )
    return {
        "items": [
            {
                "id": i.id,
                "category": i.category,
                "title": i.title,
                "content": i.content,
                "updated_at": i.updated_at.isoformat() if i.updated_at else None,
            }
            for i in items
        ]
    }


@router.post("/admission-info", status_code=status.HTTP_201_CREATED)
def add_admission_info(
    payload: AdmissionInfoCreateRequest,
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    item = CollegeAdmissionInfo(
        college_id=current_user.college_id,
        category=payload.category,
        title=payload.title.strip(),
        content=payload.content.strip(),
        updated_by=current_user.id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": "Verified admission information saved."}


@router.delete("/admission-info/{info_id}")
def delete_admission_info(
    info_id: int,
    current_user: User = Depends(require_roles("college_admin")),
    db: Session = Depends(get_db),
):
    item = db.query(CollegeAdmissionInfo).filter(CollegeAdmissionInfo.id == info_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Admission info entry not found.")
    assert_college_access(current_user, item.college_id)
    db.delete(item)
    db.commit()
    return {"message": "Admission info entry deleted."}
