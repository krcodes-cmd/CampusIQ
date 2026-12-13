from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import (
    assert_college_access,
    assert_student_record_access,
    get_current_user,
    log_activity,
    require_roles,
)
from app.models.academic import AcademicRecord, Assignment, AssignmentSubmission, Attendance, SemesterResult
from app.models.tenant import Subject
from app.models.user import Faculty, FacultyStudentAssignment, Student, User
from app.schemas import (
    AcademicRecordUpsertRequest,
    AssignmentCreateRequest,
    AssignmentGradeRequest,
    AssignmentSubmitRequest,
    BulkAttendanceRequest,
)
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api/academics", tags=["Module 2: Smart Student Management"])


def _compute_grade(total: float, max_marks: float) -> tuple[str, float, bool]:
    pct = (total / max(max_marks, 1.0)) * 100.0
    if pct >= 90:
        return "O", 10.0, False
    if pct >= 80:
        return "A+", 9.0, False
    if pct >= 70:
        return "A", 8.0, False
    if pct >= 60:
        return "B+", 7.0, False
    if pct >= 50:
        return "B", 6.0, False
    if pct >= 40:
        return "C", 5.0, False
    return "F", 0.0, True


@router.get("/students")
def list_students(
    search: Optional[str] = None,
    department_id: Optional[int] = None,
    risk_only: bool = False,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "placement_officer")),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.department),
        joinedload(Student.course),
    )
    role = current_user.role.name
    if role != "super_admin":
        q = q.filter(Student.college_id == current_user.college_id)

    if role == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac is None:
            return {"students": []}
        assigned_ids = [
            row.student_id
            for row in db.query(FacultyStudentAssignment).filter(FacultyStudentAssignment.faculty_id == fac.id).all()
        ]
        if not assigned_ids:
            return {"students": []}
        q = q.filter(Student.id.in_(assigned_ids))

    if department_id is not None:
        q = q.filter(Student.department_id == department_id)
    if risk_only:
        q = q.filter((Student.attendance_percentage < 75.0) | (Student.cgpa < 6.0) | (Student.previous_backlogs > 0))

    students = q.order_by(Student.id.asc()).all()
    if search:
        s_l = search.strip().lower()
        students = [
            st
            for st in students
            if s_l in st.user.full_name.lower()
            or s_l in st.enrollment_number.lower()
            or s_l in st.user.email.lower()
        ]

    return {
        "students": [
            {
                "id": st.id,
                "user_id": st.user_id,
                "college_id": st.college_id,
                "full_name": st.user.full_name,
                "email": st.user.email,
                "enrollment_number": st.enrollment_number,
                "department_id": st.department_id,
                "department_name": st.department.name if st.department else None,
                "department_code": st.department.code if st.department else None,
                "course_id": st.course_id,
                "course_name": st.course.name if st.course else None,
                "current_semester": st.current_semester,
                "admission_year": st.admission_year,
                "cgpa": round(st.cgpa, 2),
                "attendance_percentage": round(st.attendance_percentage, 1),
                "previous_backlogs": st.previous_backlogs,
                "study_hours_per_week": st.study_hours_per_week,
                "placement_status": st.placement_status,
                "is_low_attendance": st.attendance_percentage < 75.0,
                "is_academic_risk": st.attendance_percentage < 75.0 or st.cgpa < 6.0 or st.previous_backlogs > 0,
            }
            for st in students
        ]
    }


@router.get("/students/{student_id}")
def get_student_detail(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.department), joinedload(Student.course))
        .filter(Student.id == student_id)
        .first()
    )
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    assert_student_record_access(db, current_user, student)

    records = (
        db.query(AcademicRecord)
        .options(joinedload(AcademicRecord.subject))
        .filter(AcademicRecord.student_id == student.id)
        .order_by(AcademicRecord.semester_number.asc(), AcademicRecord.subject_id.asc())
        .all()
    )
    sem_results = (
        db.query(SemesterResult)
        .filter(SemesterResult.student_id == student.id)
        .order_by(SemesterResult.semester_number.asc())
        .all()
    )
    att_rows = (
        db.query(Attendance)
        .options(joinedload(Attendance.subject))
        .filter(Attendance.student_id == student.id)
        .order_by(Attendance.date.desc())
        .limit(60)
        .all()
    )

    return {
        "student": {
            "id": student.id,
            "user_id": student.user_id,
            "college_id": student.college_id,
            "full_name": student.user.full_name,
            "email": student.user.email,
            "phone": student.user.phone,
            "enrollment_number": student.enrollment_number,
            "department_id": student.department_id,
            "department_name": student.department.name if student.department else None,
            "course_id": student.course_id,
            "course_name": student.course.name if student.course else None,
            "current_semester": student.current_semester,
            "admission_year": student.admission_year,
            "cgpa": round(student.cgpa, 2),
            "attendance_percentage": round(student.attendance_percentage, 1),
            "previous_backlogs": student.previous_backlogs,
            "study_hours_per_week": student.study_hours_per_week,
            "skills": student.skills,
            "interests": student.interests,
            "bio": student.bio,
            "linkedin_url": student.linkedin_url,
            "github_url": student.github_url,
            "placement_status": student.placement_status,
        },
        "academic_records": [
            {
                "id": r.id,
                "subject_id": r.subject_id,
                "subject_code": r.subject.code if r.subject else None,
                "subject_name": r.subject.name if r.subject else None,
                "semester_number": r.semester_number,
                "internal_marks": r.internal_marks,
                "external_marks": r.external_marks,
                "total_marks": r.total_marks,
                "max_marks": r.max_marks,
                "grade": r.grade,
                "grade_points": r.grade_points,
                "is_backlog": r.is_backlog,
            }
            for r in records
        ],
        "semester_results": [
            {
                "semester_number": sr.semester_number,
                "sgpa": sr.sgpa,
                "cgpa": sr.cgpa,
                "credits_earned": sr.credits_earned,
                "backlogs_count": sr.backlogs_count,
            }
            for sr in sem_results
        ],
        "attendance_history": [
            {
                "id": a.id,
                "subject_id": a.subject_id,
                "subject_name": a.subject.name if a.subject else None,
                "date": a.date.isoformat(),
                "status": a.status,
            }
            for a in att_rows
        ],
    }


@router.get("/subjects")
def list_college_subjects(
    course_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Subject)
    if current_user.role.name != "super_admin":
        q = q.filter(Subject.college_id == current_user.college_id)
    if course_id is not None:
        q = q.filter(Subject.course_id == course_id)
    rows = q.order_by(Subject.semester_number.asc(), Subject.code.asc()).all()
    return {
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
            for s in rows
        ]
    }


@router.post("/attendance/bulk")
def mark_bulk_attendance(
    payload: BulkAttendanceRequest,
    current_user: User = Depends(require_roles("college_admin", "faculty")),
    db: Session = Depends(get_db),
):
    subj = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if subj is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    assert_college_access(current_user, subj.college_id)

    updated = 0
    for entry in payload.records:
        student = db.query(Student).filter(Student.id == entry.student_id).first()
        if student is None:
            continue
        assert_student_record_access(db, current_user, student)

        existing = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == student.id,
                Attendance.subject_id == subj.id,
                Attendance.date == payload.date,
            )
            .first()
        )
        if existing:
            existing.status = entry.status
            existing.marked_by = current_user.id
        else:
            db.add(
                Attendance(
                    college_id=student.college_id,
                    student_id=student.id,
                    subject_id=subj.id,
                    date=payload.date,
                    status=entry.status,
                    marked_by=current_user.id,
                )
            )
        db.flush()

        # Recompute student's overall attendance percentage
        all_att = db.query(Attendance).filter(Attendance.student_id == student.id).all()
        if all_att:
            present_count = sum(1 for a in all_att if a.status in ("present", "late"))
            pct = round((present_count / len(all_att)) * 100.0, 1)
            student.attendance_percentage = pct
            if pct < 75.0:
                create_notification(
                    db,
                    user_id=student.user_id,
                    college_id=student.college_id,
                    title="Low Attendance Alert",
                    message=f"Your overall attendance dropped to {pct:.1f}% (minimum required: 75%).",
                    category="academic_alert",
                    link="/dashboard",
                )
        updated += 1

    log_activity(db, user=current_user, action="mark_bulk_attendance", resource_type="attendance", resource_id=subj.id)
    db.commit()
    return {"message": f"Attendance recorded for {updated} student(s)."}


@router.get("/attendance")
def get_attendance_records(
    student_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Attendance).options(joinedload(Attendance.subject))
    if current_user.role.name != "super_admin":
        q = q.filter(Attendance.college_id == current_user.college_id)

    if current_user.role.name == "student":
        st = current_user.student_profile
        if st is None:
            return {"records": []}
        q = q.filter(Attendance.student_id == st.id)
    elif student_id is not None:
        st = db.query(Student).filter(Student.id == student_id).first()
        if st is None:
            raise HTTPException(status_code=404, detail="Student not found.")
        assert_student_record_access(db, current_user, st)
        q = q.filter(Attendance.student_id == st.id)

    if subject_id is not None:
        q = q.filter(Attendance.subject_id == subject_id)

    rows = q.order_by(Attendance.date.desc()).limit(200).all()
    return {
        "records": [
            {
                "id": r.id,
                "student_id": r.student_id,
                "subject_id": r.subject_id,
                "subject_name": r.subject.name if r.subject else None,
                "date": r.date.isoformat(),
                "status": r.status,
            }
            for r in rows
        ]
    }


@router.post("/marks")
def upsert_academic_record(
    payload: AcademicRecordUpsertRequest,
    current_user: User = Depends(require_roles("college_admin", "faculty")),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if student is None or subject is None:
        raise HTTPException(status_code=404, detail="Student or Subject not found.")
    assert_student_record_access(db, current_user, student)
    assert_college_access(current_user, subject.college_id)

    if payload.internal_marks > subject.max_internal_marks or payload.external_marks > subject.max_external_marks:
        raise HTTPException(
            status_code=400,
            detail=f"Marks exceed subject maximums (Internal {subject.max_internal_marks}, External {subject.max_external_marks}).",
        )

    max_total = subject.max_internal_marks + subject.max_external_marks
    total = round(payload.internal_marks + payload.external_marks, 2)
    grade, gp, is_backlog = _compute_grade(total, max_total)

    rec = (
        db.query(AcademicRecord)
        .filter(
            AcademicRecord.student_id == student.id,
            AcademicRecord.subject_id == subject.id,
            AcademicRecord.semester_number == payload.semester_number,
        )
        .first()
    )
    if rec is None:
        rec = AcademicRecord(
            college_id=student.college_id,
            student_id=student.id,
            subject_id=subject.id,
            semester_number=payload.semester_number,
            internal_marks=payload.internal_marks,
            external_marks=payload.external_marks,
            total_marks=total,
            max_marks=max_total,
            grade=grade,
            grade_points=gp,
            is_backlog=is_backlog,
            recorded_by=current_user.id,
        )
        db.add(rec)
    else:
        rec.internal_marks = payload.internal_marks
        rec.external_marks = payload.external_marks
        rec.total_marks = total
        rec.max_marks = max_total
        rec.grade = grade
        rec.grade_points = gp
        rec.is_backlog = is_backlog
        rec.recorded_by = current_user.id

    db.flush()

    # Recompute semester SGPA & overall CGPA
    all_recs = db.query(AcademicRecord).filter(AcademicRecord.student_id == student.id).all()
    if all_recs:
        sem_recs = [r for r in all_recs if r.semester_number == payload.semester_number]
        sgpa = round(sum(r.grade_points for r in sem_recs) / len(sem_recs), 2)
        cgpa = round(sum(r.grade_points for r in all_recs) / len(all_recs), 2)
        backlogs = sum(1 for r in all_recs if r.is_backlog)
        student.cgpa = cgpa
        student.previous_backlogs = backlogs

        sr = (
            db.query(SemesterResult)
            .filter(SemesterResult.student_id == student.id, SemesterResult.semester_number == payload.semester_number)
            .first()
        )
        if sr is None:
            db.add(
                SemesterResult(
                    college_id=student.college_id,
                    student_id=student.id,
                    semester_number=payload.semester_number,
                    sgpa=sgpa,
                    cgpa=cgpa,
                    credits_earned=sum(4 for r in sem_recs if not r.is_backlog),
                    backlogs_count=sum(1 for r in sem_recs if r.is_backlog),
                )
            )
        else:
            sr.sgpa = sgpa
            sr.cgpa = cgpa
            sr.backlogs_count = sum(1 for r in sem_recs if r.is_backlog)

    if is_backlog:
        create_notification(
            db,
            user_id=student.user_id,
            college_id=student.college_id,
            title=f"Low Performance Alert: {subject.code}",
            message=f"You scored {total}/{max_total} ({grade}) in {subject.name}. Please contact your faculty advisor.",
            category="academic_alert",
            link="/academics",
        )

    log_activity(db, user=current_user, action="upsert_marks", resource_type="academic_record", resource_id=student.id)
    db.commit()
    return {"message": "Marks recorded and SGPA/CGPA updated.", "grade": grade, "total_marks": total, "cgpa": student.cgpa}


@router.get("/assignments")
def list_assignments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Assignment).options(joinedload(Assignment.subject), joinedload(Assignment.submissions))
    if current_user.role.name != "super_admin":
        q = q.filter(Assignment.college_id == current_user.college_id)
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac:
            q = q.filter(Assignment.faculty_id == fac.id)

    rows = q.order_by(Assignment.due_date.desc()).all()
    student_id = current_user.student_profile.id if current_user.student_profile else None

    result = []
    for a in rows:
        item = {
            "id": a.id,
            "subject_id": a.subject_id,
            "subject_name": a.subject.name if a.subject else None,
            "subject_code": a.subject.code if a.subject else None,
            "title": a.title,
            "description": a.description,
            "due_date": a.due_date.isoformat(),
            "max_score": a.max_score,
            "submissions_count": len(a.submissions),
        }
        if student_id:
            my_sub = next((s for s in a.submissions if s.student_id == student_id), None)
            item["my_submission"] = (
                {
                    "id": my_sub.id,
                    "status": my_sub.status,
                    "score": my_sub.score,
                    "feedback": my_sub.feedback,
                    "submission_text": my_sub.submission_text,
                    "submitted_at": my_sub.submitted_at.isoformat() if my_sub.submitted_at else None,
                }
                if my_sub
                else None
            )
        else:
            item["submissions"] = [
                {
                    "id": s.id,
                    "student_id": s.student_id,
                    "status": s.status,
                    "score": s.score,
                    "feedback": s.feedback,
                    "submission_text": s.submission_text,
                    "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
                }
                for s in a.submissions
            ]
        result.append(item)
    return {"assignments": result}


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentCreateRequest,
    current_user: User = Depends(require_roles("faculty")),
    db: Session = Depends(get_db),
):
    subj = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if subj is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    assert_college_access(current_user, subj.college_id)

    fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
    if fac is None:
        raise HTTPException(status_code=403, detail="Faculty profile not found.")

    assign = Assignment(
        college_id=current_user.college_id,
        subject_id=subj.id,
        faculty_id=fac.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        due_date=payload.due_date,
        max_score=payload.max_score,
    )
    db.add(assign)
    db.commit()
    db.refresh(assign)
    return {"id": assign.id, "message": "Assignment created successfully."}


@router.post("/assignments/{assignment_id}/submit")
def submit_assignment(
    assignment_id: int,
    payload: AssignmentSubmitRequest,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    assign = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if assign is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    assert_college_access(current_user, assign.college_id)

    student = current_user.student_profile
    if student is None:
        raise HTTPException(status_code=403, detail="Student profile not found.")

    sub = (
        db.query(AssignmentSubmission)
        .filter(AssignmentSubmission.assignment_id == assign.id, AssignmentSubmission.student_id == student.id)
        .first()
    )
    now = datetime.now(timezone.utc)
    if sub is None:
        sub = AssignmentSubmission(
            college_id=student.college_id,
            assignment_id=assign.id,
            student_id=student.id,
            submission_text=payload.submission_text.strip(),
            status="submitted",
            submitted_at=now,
        )
        db.add(sub)
    else:
        sub.submission_text = payload.submission_text.strip()
        sub.status = "submitted"
        sub.submitted_at = now
    db.commit()
    return {"message": "Assignment submitted successfully."}


@router.post("/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: int,
    payload: AssignmentGradeRequest,
    current_user: User = Depends(require_roles("faculty", "college_admin")),
    db: Session = Depends(get_db),
):
    sub = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if sub is None:
        raise HTTPException(status_code=404, detail="Submission not found.")
    assert_college_access(current_user, sub.college_id)

    sub.score = payload.score
    sub.feedback = payload.feedback
    sub.status = "graded"
    sub.graded_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Submission graded."}


@router.get("/alerts")
def get_risk_alerts(
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "student")),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(joinedload(Student.user), joinedload(Student.department))
    role = current_user.role.name
    if role != "super_admin":
        q = q.filter(Student.college_id == current_user.college_id)
    if role == "student" and current_user.student_profile:
        q = q.filter(Student.id == current_user.student_profile.id)
    elif role == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac:
            ids = [
                r.student_id
                for r in db.query(FacultyStudentAssignment).filter(FacultyStudentAssignment.faculty_id == fac.id).all()
            ]
            q = q.filter(Student.id.in_(ids)) if ids else q.filter(Student.id == -1)

    students = q.filter(
        (Student.attendance_percentage < 75.0) | (Student.cgpa < 6.2) | (Student.previous_backlogs > 0)
    ).all()

    alerts = []
    for st in students:
        reasons = []
        if st.attendance_percentage < 75.0:
            reasons.append(f"Attendance {st.attendance_percentage:.1f}% (<75%)")
        if st.cgpa < 6.2:
            reasons.append(f"Low CGPA {st.cgpa:.2f}")
        if st.previous_backlogs > 0:
            reasons.append(f"{st.previous_backlogs} active backlog(s)")
        alerts.append(
            {
                "student_id": st.id,
                "student_name": st.user.full_name,
                "enrollment_number": st.enrollment_number,
                "department": st.department.code if st.department else None,
                "cgpa": st.cgpa,
                "attendance_percentage": st.attendance_percentage,
                "previous_backlogs": st.previous_backlogs,
                "severity": "High" if (st.attendance_percentage < 70 or st.previous_backlogs >= 2 or st.cgpa < 5.5) else "Moderate",
                "reasons": reasons,
            }
        )
    return {"alerts": alerts}


@router.get("/reports")
def academic_reports(
    current_user: User = Depends(require_roles("college_admin", "faculty")),
    db: Session = Depends(get_db),
):
    cid = current_user.college_id
    students = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.department), joinedload(Student.course))
        .filter(Student.college_id == cid)
        .all()
    )
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac:
            ids = {
                r.student_id
                for r in db.query(FacultyStudentAssignment).filter(FacultyStudentAssignment.faculty_id == fac.id).all()
            }
            students = [s for s in students if s.id in ids]

    cgpa_bands = {"Distinction (>=8.5)": 0, "First Class (7.0-8.49)": 0, "Second Class (6.0-6.99)": 0, "At-Risk (<6.0)": 0}
    for s in students:
        if s.cgpa >= 8.5:
            cgpa_bands["Distinction (>=8.5)"] += 1
        elif s.cgpa >= 7.0:
            cgpa_bands["First Class (7.0-8.49)"] += 1
        elif s.cgpa >= 6.0:
            cgpa_bands["Second Class (6.0-6.99)"] += 1
        else:
            cgpa_bands["At-Risk (<6.0)"] += 1

    return {
        "total_students": len(students),
        "avg_cgpa": round(sum(s.cgpa for s in students) / max(len(students), 1), 2),
        "avg_attendance": round(sum(s.attendance_percentage for s in students) / max(len(students), 1), 1),
        "cgpa_distribution": [{"band": k, "count": v} for k, v in cgpa_bands.items()],
        "student_rows": [
            {
                "id": s.id,
                "name": s.user.full_name,
                "enrollment_number": s.enrollment_number,
                "department": s.department.code if s.department else None,
                "semester": s.current_semester,
                "cgpa": s.cgpa,
                "attendance": s.attendance_percentage,
                "backlogs": s.previous_backlogs,
            }
            for s in students
        ],
    }
