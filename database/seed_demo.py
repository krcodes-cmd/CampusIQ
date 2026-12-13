"""
CampusIQ Idempotent Fictional Demo Database Seeder.

Strictly separated from public UCI ML training datasets.
Seeds:
- 5 Roles + 1 Super Admin
- 3 Active Demo Colleges (AIT, NEC, HCE) + 2 Pending College Registration Requests
- Departments, Courses, Subjects, College Admins, Faculty, Placement Officers, 21 Students
- Distinct CollegeAdmissionInfo per college (for grounded AI Admission Assistant)
- Academic records, attendance, assignments, submissions, semester SGPA/CGPA
- Admission applications across pending / assigned / verified / approved / rejected
- 20 Predefined Job Roles, Career Skills, Interview Question Bank
- Real PDF & DOCX sample resumes -> analyzed via Resume Analyzer + Career Engine
- Real ML predictions via Performance ML Service + syncs real model_metrics.json into DB
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from docx import Document as DocxDocument
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    AcademicRecord,
    ActivityLog,
    AdmissionApplication,
    AdmissionDocument,
    AdmissionVerification,
    Announcement,
    Assignment,
    AssignmentSubmission,
    Attendance,
    AuditLog,
    CareerSkill,
    College,
    CollegeAdmissionInfo,
    CollegeRegistrationRequest,
    Course,
    Department,
    Faculty,
    FacultyStudentAssignment,
    InterviewQuestion,
    JobRole,
    ModelMetadata,
    Notification,
    PlacementDrive,
    PlacementOfficer,
    Resume,
    ResumeAnalysis,
    Role,
    Semester,
    SemesterResult,
    Student,
    Subject,
    SystemConfig,
    User,
)
from app.services.career_engine import generate_career_recommendations
from app.services.performance_ml import predict_and_save_for_student
from app.services.resume_analyzer import analyze_resume_content, extract_resume_text
from database.seed_data_catalog import CAREER_SKILLS, JOB_ROLES, build_interview_questions


def _create_pdf_file(target_path: Path, lines: list[str]) -> int:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(target_path), pagesize=letter)
    c.setFont("Helvetica-Bold", 13)
    y = 755
    for idx, ln in enumerate(lines):
        if idx == 1:
            c.setFont("Helvetica", 10)
        if ln.isupper() and len(ln) < 30:
            c.setFont("Helvetica-Bold", 11)
        elif idx > 1:
            c.setFont("Helvetica", 10)
        c.drawString(45, y, ln[:95])
        y -= 16
        if y < 50:
            c.showPage()
            y = 755
    c.save()
    return target_path.stat().st_size


def _create_docx_file(target_path: Path, lines: list[str]) -> int:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    doc = DocxDocument()
    for idx, ln in enumerate(lines):
        if idx == 0:
            doc.add_heading(ln, level=1)
        elif ln.isupper() and len(ln) < 30:
            doc.add_heading(ln, level=2)
        else:
            doc.add_paragraph(ln)
    doc.save(str(target_path))
    return target_path.stat().st_size


def sync_model_metadata(db) -> None:
    metrics_file = settings.models_root / "model_metrics.json"
    if not metrics_file.exists():
        print("[WARN] models/model_metrics.json not found; skipping model metadata sync.")
        return
    data = json.loads(metrics_file.read_text(encoding="utf-8"))
    for entry in data.get("models", []):
        existing = db.query(ModelMetadata).filter(ModelMetadata.model_key == entry["model_key"]).first()
        if existing is None:
            existing = ModelMetadata(model_key=entry["model_key"])
            db.add(existing)
        existing.model_name = entry["model_name"]
        existing.algorithm = entry["algorithm"]
        existing.dataset_name = entry["dataset_name"]
        existing.dataset_source_url = entry["dataset_source_url"]
        existing.dataset_license = entry["dataset_license"]
        existing.features_used = entry["features_used"]
        existing.metrics = entry["metrics"]
        existing.confusion_matrix = entry.get("confusion_matrix")
        existing.train_samples = entry["train_samples"]
        existing.test_samples = entry["test_samples"]
        existing.limitations = entry["limitations"]
        existing.artifact_path = entry["artifact_path"]
    db.flush()


def seed_catalog(db) -> list[JobRole]:
    roles = []
    for item in JOB_ROLES:
        jr = db.query(JobRole).filter(JobRole.title == item["title"]).first()
        if jr is None:
            jr = JobRole(**item)
            db.add(jr)
            db.flush()
        roles.append(jr)

    for name, cat, branch in CAREER_SKILLS:
        if db.query(CareerSkill).filter(CareerSkill.name == name).first() is None:
            db.add(CareerSkill(name=name, category=cat, branch=branch, description=f"{cat} competency for {branch}."))

    if db.query(InterviewQuestion).count() == 0:
        for q_data in build_interview_questions():
            db.add(InterviewQuestion(**q_data))

    db.flush()
    return roles


def seed_demo() -> None:
    db = SessionLocal()
    try:
        sync_model_metadata(db)
        job_roles = seed_catalog(db)
        role_by_title = {jr.title: jr for jr in job_roles}

        # Check if demo colleges already seeded
        if db.query(User).filter(User.email == "superadmin@campusiq.edu").first() is not None:
            db.commit()
            print("[OK] Demo database already seeded (catalog & model metadata synchronized).")
            return

        print("[INFO] Seeding CampusIQ fictional demo database...")

        # 1. Roles
        role_defs = [
            ("super_admin", "Platform-wide authority managing colleges, approvals, accounts, and audits"),
            ("college_admin", "Institutional administrator managing college academics, admissions, and staff"),
            ("faculty", "Teaching staff managing assigned students, attendance, marks, and doc verification"),
            ("placement_officer", "Training & placement lead managing readiness, resumes, and recruitment drives"),
            ("student", "Enrolled learner accessing academics, predictions, resumes, career, and interviews"),
        ]
        role_map = {}
        for rname, rdesc in role_defs:
            r = Role(name=rname, description=rdesc)
            db.add(r)
            db.flush()
            role_map[rname] = r

        # 2. Super Admin
        super_admin = User(
            email="superadmin@campusiq.edu",
            password_hash=hash_password("SuperAdmin@123"),
            full_name="Dr. Vikramaditya Rao",
            phone="+91-98100-00001",
            role_id=role_map["super_admin"].id,
            college_id=None,
            is_active=True,
        )
        db.add(super_admin)
        db.flush()

        # 3. Three Active Demo Colleges
        now = datetime.now(timezone.utc)
        colleges_spec = [
            {
                "name": "Apex Institute of Technology",
                "code": "AIT",
                "domain": "apex.edu",
                "type": "Private",
                "affil": "State Technical University",
                "reg": "AICTE-PRV-2016-4412",
                "addr": "Sector 14, Knowledge Park, Bengaluru 560100",
                "web": "https://apex-tech.example.edu",
                "principal": "Dr. Ananya Deshmukh",
                "fee_cse": 145000.0,
                "fee_other": 125000.0,
                "deadline": "July 20, 2027",
                "hostel_note": "On-campus AC and Non-AC hostels available at INR 92,000/year including mess.",
                "scholarship": "Merit Tuition Waiver: 50% fee waiver for JEE Main >= 94 percentile or 95%+ in Class 12 PCM.",
            },
            {
                "name": "National Engineering College",
                "code": "NEC",
                "domain": "nec.edu",
                "type": "Government",
                "affil": "Central Autonomous Engineering Board",
                "reg": "GOV-AICTE-1998-1029",
                "addr": "University Road, Civil Lines, Pune 411005",
                "web": "https://nec-gov.example.edu",
                "principal": "Prof. Rajeshwar Kulkarni",
                "fee_cse": 62000.0,
                "fee_other": 58000.0,
                "deadline": "June 30, 2027",
                "hostel_note": "Government subsidized hostels available at INR 34,000/year based on merit rank.",
                "scholarship": "State Post-Matric & Pragati Scholarships supported for eligible income and merit categories.",
            },
            {
                "name": "Horizon College of Engineering",
                "code": "HCE",
                "domain": "horizon.edu",
                "type": "Private",
                "affil": "Deemed Innovation University",
                "reg": "AICTE-PRV-2019-7781",
                "addr": "IT Corridor, Phase 2, Hyderabad 500081",
                "web": "https://horizon-eng.example.edu",
                "principal": "Dr. Meenakshi Iyer",
                "fee_cse": 160000.0,
                "fee_other": 135000.0,
                "deadline": "August 5, 2027",
                "hostel_note": "Smart studio residences available at INR 1,05,000/year with shuttle connectivity.",
                "scholarship": "Horizon Innovation Fellowship: 40% tuition grant for top 10% entrance rankers.",
            },
        ]

        student_profiles_pool = [
            # (Name, DeptCode, Sem, Attendance, Backlogs, StudyHrs, CGPA_target, Skills, Interests, ResumeRole, PlacementStatus)
            ("Aarav Sharma", "CSE", 6, 92.5, 0, 16.0, 9.1, [("Python", 5), ("FastAPI", 4), ("PostgreSQL", 4), ("PyTorch", 4), ("Machine Learning", 4), ("Docker", 3), ("Git", 4)], ["Artificial Intelligence", "Backend Systems", "Machine Learning"], "Machine Learning Engineer", "seeking"),
            ("Diya Patel", "CSE", 6, 88.0, 0, 14.0, 8.6, [("JavaScript", 4), ("React", 4), ("Node.js", 4), ("HTML", 5), ("CSS", 4), ("SQL", 3), ("Tailwind CSS", 4), ("Git", 4)], ["Web Applications", "Frontend UI", "SaaS Products"], "Full Stack Developer", "placed"),
            ("Rohan Verma", "CSE", 6, 68.5, 2, 5.0, 5.4, [("Python", 2), ("HTML", 3), ("SQL", 2)], ["Web Development", "Data Analytics"], "Python Developer", "seeking"),
            ("Sneha Nair", "ECE", 6, 90.0, 0, 15.0, 8.8, [("Embedded C", 4), ("C", 4), ("RTOS", 4), ("ARM Cortex", 4), ("Microcontrollers", 4), ("UART", 4), ("SPI", 3), ("I2C", 3)], ["IoT Firmware", "Embedded Systems", "Robotics"], "Embedded Systems Engineer", "seeking"),
            ("Karan Malhotra", "ECE", 4, 71.0, 1, 6.5, 6.1, [("Verilog", 3), ("FPGA", 2), ("Circuit Design", 3)], ["Chip Design", "Digital VLSI"], "VLSI Engineer", "seeking"),
            ("Anjali Reddy", "ME", 6, 86.5, 0, 13.0, 8.2, [("AutoCAD", 4), ("SolidWorks", 4), ("ANSYS", 4), ("Thermodynamics", 4), ("FEA", 3), ("CAD", 4)], ["Product Design", "Thermal Simulation", "Automotive"], "Mechanical Engineer", "seeking"),
            ("Siddharth Joshi", "CSE", 4, 81.0, 0, 11.0, 7.6, [("Python", 4), ("SQL", 4), ("Pandas", 4), ("Power BI", 3), ("Excel", 4), ("Statistics", 3)], ["Business Intelligence", "Data Analytics"], "Data Analyst", "seeking"),
        ]

        # Seed each college cleanly
        for c_idx, spec in enumerate(colleges_spec):
            college = College(
                name=spec["name"],
                code=spec["code"],
                official_email=f"info@{spec['domain']}",
                contact_number=f"+91-80-4000-100{c_idx+1}",
                address=spec["addr"],
                website=spec["web"],
                university_affiliation=spec["affil"],
                registration_number=spec["reg"],
                college_type=spec["type"],
                principal_name=spec["principal"],
                principal_email=f"principal@{spec['domain']}",
                is_active=True,
                approved_at=now - timedelta(days=90),
            )
            db.add(college)
            db.flush()

            # Departments & Courses
            dept_specs = [
                ("Computer Science & Engineering", "CSE", "Dr. S. Subramanian"),
                ("Electronics & Communication Engineering", "ECE", "Dr. Kavita Krishnan"),
                ("Mechanical Engineering", "ME", "Prof. Arvind Bhat"),
            ]
            dept_map = {}
            course_map = {}
            subject_map = {}
            for d_name, d_code, hod in dept_specs:
                d = Department(college_id=college.id, name=d_name, code=d_code, head_name=hod)
                db.add(d)
                db.flush()
                dept_map[d_code] = d

                fee = spec["fee_cse"] if d_code == "CSE" else spec["fee_other"]
                cr = Course(
                    college_id=college.id,
                    department_id=d.id,
                    name=f"B.Tech {d_name}",
                    code=f"BT{d_code}",
                    duration_semesters=8,
                    annual_fee=fee,
                    intake_capacity=120 if d_code == "CSE" else 60,
                    eligibility_criteria="10+2 with Physics, Chemistry, Mathematics (min 60% aggregate) + JEE Main / State CET.",
                )
                db.add(cr)
                db.flush()
                course_map[d_code] = cr
                db.add(Semester(college_id=college.id, course_id=cr.id, semester_number=6, academic_year="2026-27"))

                subj_defs = {
                    "CSE": [
                        (f"{spec['code']}-CS501", "Machine Learning Foundations", 5),
                        (f"{spec['code']}-CS502", "Database Management Systems", 5),
                        (f"{spec['code']}-CS601", "Distributed Cloud Systems", 6),
                        (f"{spec['code']}-CS602", "Software Engineering & Testing", 6),
                    ],
                    "ECE": [
                        (f"{spec['code']}-EC501", "Embedded Systems & RTOS", 5),
                        (f"{spec['code']}-EC502", "Digital VLSI Design", 5),
                        (f"{spec['code']}-EC601", "Signal Processing", 6),
                    ],
                    "ME": [
                        (f"{spec['code']}-ME501", "Applied Thermodynamics", 5),
                        (f"{spec['code']}-ME502", "Finite Element Analysis", 5),
                        (f"{spec['code']}-ME601", "CAD/CAM & Manufacturing", 6),
                    ],
                }[d_code]
                subject_map[d_code] = []
                for scode, sname, snum in subj_defs:
                    subj = Subject(
                        college_id=college.id,
                        course_id=cr.id,
                        semester_number=snum,
                        code=scode,
                        name=sname,
                        credits=4,
                        max_internal_marks=30.0,
                        max_external_marks=70.0,
                    )
                    db.add(subj)
                    db.flush()
                    subject_map[d_code].append(subj)

            # College Admin
            c_admin = User(
                email=f"admin@{spec['domain']}",
                password_hash=hash_password("Admin@123"),
                full_name=f"{spec['code']} Admin ({spec['principal'].split()[-1]})",
                phone=f"+91-98200-1000{c_idx+1}",
                role_id=role_map["college_admin"].id,
                college_id=college.id,
                created_by=super_admin.id,
                is_active=True,
            )
            db.add(c_admin)
            db.flush()

            # Placement Officer
            po_user = User(
                email=f"placement@{spec['domain']}",
                password_hash=hash_password("Placement@123"),
                full_name=f"Meera Menon ({spec['code']} TPO)",
                phone=f"+91-98300-2000{c_idx+1}",
                role_id=role_map["placement_officer"].id,
                college_id=college.id,
                created_by=super_admin.id,
                is_active=True,
            )
            db.add(po_user)
            db.flush()
            db.add(
                PlacementOfficer(
                    user_id=po_user.id,
                    college_id=college.id,
                    employee_id=f"{spec['code']}-TPO-01",
                    designation="Head of Training & Placement",
                    office_contact=po_user.phone,
                )
            )

            # Faculty (2 per college: CSE + ECE/ME)
            fac1_user = User(
                email=f"faculty@{spec['domain']}",
                password_hash=hash_password("Faculty@123"),
                full_name=f"Prof. Rajesh Nair ({spec['code']})",
                phone=f"+91-98400-3000{c_idx+1}",
                role_id=role_map["faculty"].id,
                college_id=college.id,
                created_by=super_admin.id,
                is_active=True,
            )
            fac2_user = User(
                email=f"faculty2@{spec['domain']}",
                password_hash=hash_password("Faculty@123"),
                full_name=f"Dr. Priya Iyer ({spec['code']})",
                phone=f"+91-98400-4000{c_idx+1}",
                role_id=role_map["faculty"].id,
                college_id=college.id,
                created_by=super_admin.id,
                is_active=True,
            )
            db.add_all([fac1_user, fac2_user])
            db.flush()
            fac_cse = Faculty(
                user_id=fac1_user.id,
                college_id=college.id,
                department_id=dept_map["CSE"].id,
                employee_id=f"{spec['code']}-FAC-01",
                designation="Associate Professor",
                specialization="Machine Learning & Distributed Systems",
            )
            fac_eng = Faculty(
                user_id=fac2_user.id,
                college_id=college.id,
                department_id=dept_map["ECE"].id,
                employee_id=f"{spec['code']}-FAC-02",
                designation="Assistant Professor",
                specialization="Embedded Systems & Applied Mechanics",
            )
            db.add_all([fac_cse, fac_eng])
            db.flush()

            # College-Specific Verified Admission Information (strictly distinct per college!)
            kb_entries = [
                ("fees", f"Tuition & Hostel Fees at {spec['name']}",
                 f"Annual B.Tech CSE Tuition at {spec['name']} ({spec['code']}) is INR {spec['fee_cse']:,.0f}, and ECE/ME Tuition is INR {spec['fee_other']:,.0f}. {spec['hostel_note']}"),
                ("eligibility", f"Eligibility Criteria for {spec['name']}",
                 f"Applicants to {spec['name']} must pass 10+2 with Physics, Chemistry, and Mathematics securing at least 60% aggregate (55% for reserved categories) and hold a valid JEE Main or State CET score."),
                ("procedures", f"Admission Process at {spec['name']}",
                 f"1) Register and submit the online application on CampusIQ with marksheets. 2) College Admin assigns your file to a Faculty Verifier. 3) Faculty verifies documents. 4) College Admin issues final admission decision."),
                ("documents", f"Required Documents for {spec['name']}",
                 "Mandatory documents: Class 10 Marksheet, Class 12 Marksheet, Entrance Scorecard (JEE/CET), Transfer/Migration Certificate, Government Photo ID, and Passport Photograph."),
                ("deadlines", f"Admission Deadlines for {spec['name']}",
                 f"Online application submission closes on {spec['deadline']}. Document verification completes within 5 working days of submission."),
                ("scholarships", f"Scholarships at {spec['name']}", spec["scholarship"]),
                ("contact", f"Admissions Helpdesk — {spec['name']}",
                 f"Admissions Office: {spec['addr']}. Official Email: info@{spec['domain']}. Phone: +91-80-4000-100{c_idx+1}."),
            ]
            for cat, title, content in kb_entries:
                db.add(
                    CollegeAdmissionInfo(
                        college_id=college.id,
                        category=cat,
                        title=title,
                        content=content,
                        updated_by=c_admin.id,
                    )
                )

            # Create assignments for CSE & ECE
            assign_cse = Assignment(
                college_id=college.id,
                subject_id=subject_map["CSE"][2].id,
                faculty_id=fac_cse.id,
                title="Distributed Cache & API Design Lab",
                description="Design an idempotent REST API backed by PostgreSQL indexes and submit architecture notes.",
                due_date=now + timedelta(days=7),
                max_score=20.0,
            )
            assign_ece = Assignment(
                college_id=college.id,
                subject_id=subject_map["ECE"][0].id,
                faculty_id=fac_eng.id,
                title="FreeRTOS Task Scheduling Analysis",
                description="Implement two periodic sensor tasks with priority inversion protection using mutexes.",
                due_date=now + timedelta(days=10),
                max_score=20.0,
            )
            db.add_all([assign_cse, assign_ece])
            db.flush()

            # Students (7 per college = 21 total)
            college_students = []
            for s_idx, (sname, dcode, sem, att_pct, backlogs, study_hrs, cgpa_target, skills_list, interests, target_role_title, p_status) in enumerate(student_profiles_pool):
                # Make primary demo student email simple for College 1 (student@apex.edu)
                email = (
                    f"student@{spec['domain']}"
                    if s_idx == 0
                    else f"student{s_idx+1}@{spec['domain']}"
                )
                display_name = sname if c_idx == 0 else f"{sname} ({spec['code']})"
                stu_user = User(
                    email=email,
                    password_hash=hash_password("Student@123"),
                    full_name=display_name,
                    phone=f"+91-98500-{c_idx+1}00{s_idx+1}",
                    role_id=role_map["student"].id,
                    college_id=college.id,
                    created_by=super_admin.id,
                    is_active=True,
                )
                db.add(stu_user)
                db.flush()

                stu = Student(
                    user_id=stu_user.id,
                    college_id=college.id,
                    department_id=dept_map[dcode].id,
                    course_id=course_map[dcode].id,
                    enrollment_number=f"{spec['code']}-2023-{dcode}-{s_idx+1:03d}",
                    current_semester=sem,
                    admission_year=2023 if sem >= 5 else 2024,
                    cgpa=cgpa_target,
                    attendance_percentage=att_pct,
                    previous_backlogs=backlogs,
                    study_hours_per_week=study_hrs,
                    skills=[{"name": sk, "level": lvl} for sk, lvl in skills_list],
                    interests=interests,
                    bio=f"Undergraduate {dcode} student at {spec['name']} focused on {', '.join(interests[:2])}.",
                    linkedin_url=f"https://linkedin.com/in/{spec['code'].lower()}-student-{s_idx+1}",
                    github_url=f"https://github.com/{spec['code'].lower()}-dev-{s_idx+1}",
                    placement_eligible=(backlogs == 0 and cgpa_target >= 6.5),
                    placement_status=p_status,
                )
                db.add(stu)
                db.flush()
                college_students.append((stu, stu_user, dcode, target_role_title))

                # Assign student to appropriate department faculty
                assigned_fac = fac_cse if dcode == "CSE" else fac_eng
                db.add(FacultyStudentAssignment(college_id=college.id, faculty_id=assigned_fac.id, student_id=stu.id))

                # Seed Semester Results (Sem 4 & Sem 5)
                db.add(
                    SemesterResult(
                        college_id=college.id,
                        student_id=stu.id,
                        semester_number=max(1, sem - 2),
                        sgpa=round(max(4.5, min(9.8, cgpa_target - 0.15)), 2),
                        cgpa=round(max(4.5, min(9.8, cgpa_target - 0.10)), 2),
                        credits_earned=20,
                        backlogs_count=max(0, backlogs - 1),
                    )
                )
                db.add(
                    SemesterResult(
                        college_id=college.id,
                        student_id=stu.id,
                        semester_number=max(2, sem - 1),
                        sgpa=cgpa_target,
                        cgpa=cgpa_target,
                        credits_earned=20 if backlogs == 0 else 16,
                        backlogs_count=backlogs,
                    )
                )

                # Seed Subject Marks matching target CGPA
                subjs = subject_map[dcode]
                for subj_i, subj in enumerate(subjs):
                    if backlogs > 0 and subj_i == 0:
                        internal, external = 11.0, 24.0
                        grade, gp, is_bl = "F", 0.0, True
                    elif cgpa_target >= 8.5:
                        internal, external = 27.0, 61.0
                        grade, gp, is_bl = "A+", 9.0, False
                    elif cgpa_target >= 7.5:
                        internal, external = 23.0, 54.0
                        grade, gp, is_bl = "A", 8.0, False
                    else:
                        internal, external = 17.0, 41.0
                        grade, gp, is_bl = "B", 6.0, False
                    db.add(
                        AcademicRecord(
                            college_id=college.id,
                            student_id=stu.id,
                            subject_id=subj.id,
                            semester_number=subj.semester_number,
                            internal_marks=internal,
                            external_marks=external,
                            total_marks=internal + external,
                            max_marks=100.0,
                            grade=grade,
                            grade_points=gp,
                            is_backlog=is_bl,
                            recorded_by=assigned_fac.user_id,
                        )
                    )

                # Seed 10 attendance records matching att_pct
                present_target = round(att_pct / 10.0)
                for day_offset in range(10):
                    att_status = "present" if day_offset < present_target else "absent"
                    db.add(
                        Attendance(
                            college_id=college.id,
                            student_id=stu.id,
                            subject_id=subjs[0].id,
                            date=date.today() - timedelta(days=day_offset + 1),
                            status=att_status,
                            marked_by=assigned_fac.user_id,
                        )
                    )

                # Assignment submission
                target_assign = assign_cse if dcode == "CSE" else assign_ece
                if dcode in ("CSE", "ECE"):
                    score_val = 18.0 if cgpa_target >= 8.5 else (15.0 if cgpa_target >= 7.0 else 9.0)
                    db.add(
                        AssignmentSubmission(
                            college_id=college.id,
                            assignment_id=target_assign.id,
                            student_id=stu.id,
                            submission_text="Completed implementation with benchmark metrics and unit test verification.",
                            score=score_val,
                            feedback="Good technical clarity." if score_val >= 14 else "Expand test edge cases.",
                            status="graded",
                            submitted_at=now - timedelta(days=2),
                            graded_at=now - timedelta(days=1),
                        )
                    )

                # Generate REAL Resume File (PDF for even, DOCX for odd) for first 4 students per college
                if s_idx < 4:
                    skill_names = [sk for sk, _ in skills_list]
                    resume_lines = [
                        display_name,
                        f"Email: {email} | Phone: +91-98500-{c_idx+1}00{s_idx+1}",
                        f"GitHub: github.com/{spec['code'].lower()}-dev-{s_idx+1} | LinkedIn: linkedin.com/in/{spec['code'].lower()}-{s_idx+1}",
                        "EDUCATION",
                        f"B.Tech {dept_map[dcode].name} — {spec['name']} (CGPA: {cgpa_target}/10, Sem {sem})",
                        "TECHNICAL SKILLS",
                        ", ".join(skill_names),
                        "PROJECTS",
                        f"- Engineered an automated {interests[0]} platform using {skill_names[0]} and {skill_names[1] if len(skill_names) > 1 else 'Git'}, improving processing throughput by 35%.",
                        "- Built end-to-end validation test suites serving 200+ simulated academic records in <120 ms.",
                        "EXPERIENCE",
                        f"- Engineering Intern, TechLabs ({spec['code']} Partner): Developed modular components and reduced defect rate by 22%.",
                        "CERTIFICATIONS",
                        f"- Verified {target_role_title} Foundations Certificate (2026)",
                    ]
                    if s_idx % 2 == 0:
                        fname = f"{stu.enrollment_number}_Resume.pdf"
                        rel_p = f"resumes/college_{college.id}/{fname}"
                        abs_p = settings.upload_root / rel_p
                        fsize = _create_pdf_file(abs_p, resume_lines)
                        ftype = "pdf"
                    else:
                        fname = f"{stu.enrollment_number}_Resume.docx"
                        rel_p = f"resumes/college_{college.id}/{fname}"
                        abs_p = settings.upload_root / rel_p
                        fsize = _create_docx_file(abs_p, resume_lines)
                        ftype = "docx"

                    txt, readable, warn = extract_resume_text(abs_p, ftype)
                    res_row = Resume(
                        college_id=college.id,
                        student_id=stu.id,
                        file_name=fname,
                        file_type=ftype,
                        file_path=rel_p,
                        file_size=fsize,
                        extracted_text=txt,
                        is_readable=readable,
                        parse_warning=warn,
                    )
                    db.add(res_row)
                    db.flush()

                    matched_role = role_by_title.get(target_role_title)
                    analysis_dict = analyze_resume_content(txt, readable, warn, job_role=matched_role)
                    db.add(
                        ResumeAnalysis(
                            college_id=college.id,
                            resume_id=res_row.id,
                            student_id=stu.id,
                            job_role_id=matched_role.id if matched_role else None,
                            **analysis_dict,
                        )
                    )

                # Run REAL Career Recommendations & REAL ML Performance Predictions
                generate_career_recommendations(db, stu, top_k=5)
                predict_and_save_for_student(db, stu, notify_on_high_risk=True)

            # Seed Admission Applications across all workflow states
            adm_specs = [
                ("Neha Kulkarni", "neha.k@example.com", 91.4, 94.0, "pending", None, None),
                ("Arjun Deshpande", "arjun.d@example.com", 84.2, 86.5, "assigned", fac_cse.id, None),
                ("Tanvi Rao", "tanvi.r@example.com", 88.6, 89.0, "verified", fac_cse.id, "Documents verified against original board records."),
                (college_students[0][1].full_name, college_students[0][1].email, 93.0, 95.5, "approved", fac_cse.id, "Approved under merit quota."),
                ("Kabir Sinha", "kabir.s@example.com", 54.0, 48.0, "rejected", fac_eng.id, "Does not meet minimum 60% PCM eligibility criterion."),
            ]
            for a_idx, (aname, aemail, pct, ent, st_val, afac_id, notes) in enumerate(adm_specs):
                target_user_id = college_students[0][1].id if a_idx == 3 else None
                app_row = AdmissionApplication(
                    college_id=college.id,
                    student_user_id=target_user_id,
                    applicant_name=aname,
                    applicant_email=aemail,
                    applicant_phone=f"+91-98700-{c_idx+1}10{a_idx}",
                    date_of_birth="2006-05-14",
                    gender="Female" if a_idx in (0, 2) else "Male",
                    address=spec["addr"],
                    previous_qualification="Class 12 (PCM)",
                    previous_institution="Central Public Senior Secondary School",
                    previous_percentage=pct,
                    entrance_score=ent,
                    course_id=course_map["CSE"].id,
                    status=st_val,
                    assigned_faculty_id=afac_id,
                    final_decision_by=c_admin.id if st_val in ("approved", "rejected") else None,
                    final_decision_notes=notes if st_val in ("approved", "rejected") else None,
                    final_decision_at=now if st_val in ("approved", "rejected") else None,
                )
                db.add(app_row)
                db.flush()

                doc_name = f"{spec['code']}_App_{app_row.id}_Marksheet.pdf"
                doc_rel = f"admissions/college_{college.id}/{doc_name}"
                doc_size = _create_pdf_file(
                    settings.upload_root / doc_rel,
                    [
                        f"OFFICIAL ACADEMIC TRANSCRIPT — {aname}",
                        f"Institution: Central Public Senior Secondary School",
                        f"Board Aggregate Percentage: {pct}% | Entrance Percentile: {ent}",
                        f"Target College: {spec['name']} ({spec['code']})",
                    ],
                )
                db.add(
                    AdmissionDocument(
                        college_id=college.id,
                        application_id=app_row.id,
                        document_type="Class 12 Marksheet",
                        file_name=doc_name,
                        file_path=doc_rel,
                        file_size=doc_size,
                    )
                )
                if st_val in ("verified", "approved"):
                    db.add(
                        AdmissionVerification(
                            college_id=college.id,
                            application_id=app_row.id,
                            faculty_id=afac_id or fac_cse.id,
                            verification_status="verified",
                            feedback=notes or "All academic certificates verified.",
                        )
                    )

            # Seed Placement Drives
            db.add(
                PlacementDrive(
                    college_id=college.id,
                    company_name="CloudScale Systems India",
                    job_role_title="Software Engineer",
                    package_lpa=12.5,
                    min_cgpa=7.0,
                    eligible_branches=["CSE", "ECE"],
                    drive_date=date.today() + timedelta(days=18),
                    application_deadline=date.today() + timedelta(days=12),
                    description="Full-time graduate hiring drive for backend & cloud platform engineering.",
                    status="upcoming",
                    created_by=po_user.id,
                )
            )
            db.add(
                PlacementDrive(
                    college_id=college.id,
                    company_name="QuantEdge Analytics",
                    job_role_title="Data Scientist",
                    package_lpa=14.0,
                    min_cgpa=7.5,
                    eligible_branches=["CSE"],
                    drive_date=date.today() + timedelta(days=25),
                    application_deadline=date.today() + timedelta(days=16),
                    description="Applied ML & data science role focusing on Python, Scikit-learn, and SQL.",
                    status="upcoming",
                    created_by=po_user.id,
                )
            )

            # Seed Announcements & Notifications
            db.add(
                Announcement(
                    college_id=college.id,
                    author_id=c_admin.id,
                    title=f"Mid-Semester Internal Assessment Schedule ({spec['code']})",
                    content="Internal assessments begin next Monday. Maintain >=75% attendance to avoid detention warnings.",
                    target_role="all",
                    priority="important",
                )
            )
            db.add(
                Announcement(
                    college_id=college.id,
                    author_id=fac_cse.user_id,
                    title="Resume & Placement Readiness Clinic",
                    content="Upload your latest PDF/DOCX resume in CampusIQ AI Resume Analyzer and target your preferred engineering role.",
                    target_role="student",
                    priority="normal",
                )
            )

            db.add(
                Notification(
                    college_id=college.id,
                    user_id=college_students[0][1].id,
                    title="Welcome to CampusIQ",
                    message=f"Your student portal for {spec['name']} is active. Explore AI Career, Resume Analyzer, and ML Predictions.",
                    category="system",
                    link="/dashboard",
                )
            )

        # 4. Pending College Registration Requests for Super Admin Review
        pending_reqs = [
            (
                "Vanguard Institute of Engineering & AI",
                "admissions@vanguard-eng.example.edu",
                "registrar@vanguard-eng.example.edu",
                "+91-44-2900-4411",
                "OMR Knowledge Corridor, Chennai 600119",
                "https://vanguard-eng.example.edu",
                "Anna Technical University",
                "AICTE-TN-2025-8821",
                "Private",
                "Dr. Karthik Natarajan",
                "+91-98401-77112",
                "principal@vanguard-eng.example.edu",
            ),
            (
                "Government Polytechnic & Engineering College",
                "office@gpec-state.example.edu",
                "registrar@gpec-state.example.edu",
                "+91-79-2650-3320",
                "Sector 28, Gandhinagar 382028",
                "https://gpec-state.example.edu",
                "Gujarat Technological Board",
                "GOV-TEB-2024-3190",
                "Government",
                "Prof. Harshvardhan Mehta",
                "+91-98250-55410",
                "principal@gpec-state.example.edu",
            ),
        ]
        for idx, pr in enumerate(pending_reqs):
            doc_fname = f"reg_doc_{idx+1}.pdf"
            doc_rel = f"college_registrations/{doc_fname}"
            _create_pdf_file(
                settings.upload_root / doc_rel,
                [
                    f"INSTITUTIONAL RECOGNITION & AFFILIATION CERTIFICATE",
                    f"College: {pr[0]}",
                    f"Type: {pr[8]} | Affiliation: {pr[6]}",
                    f"Registration / AICTE Reference: {pr[7]}",
                    f"Principal / Director: {pr[9]} ({pr[11]})",
                ],
            )
            db.add(
                CollegeRegistrationRequest(
                    college_name=pr[0],
                    official_email=pr[1],
                    institutional_email=pr[2],
                    contact_number=pr[3],
                    address=pr[4],
                    website=pr[5],
                    university_affiliation=pr[6],
                    registration_details=pr[7],
                    college_type=pr[8],
                    principal_name=pr[9],
                    principal_contact=pr[10],
                    principal_email=pr[11],
                    supporting_doc_path=doc_rel,
                    supporting_doc_name=doc_fname,
                    status="pending",
                )
            )

        # 5. System Configurations & Initial Audit Logs
        for k, v, d in [
            ("platform_name", "CampusIQ", "Official multi-college platform display title"),
            ("min_attendance_threshold", "75", "Minimum attendance percentage before risk alerts trigger"),
            ("excluded_modules", "Personalized Learning Path Generator", "Intentionally excluded from current scope per PS-1"),
            ("max_upload_size_mb", "5", "Maximum allowed document/resume upload size in megabytes"),
        ]:
            db.add(SystemConfig(key=k, value=v, description=d, updated_by=super_admin.id))

        db.add(
            AuditLog(
                actor_id=super_admin.id,
                event_type="platform_seeded",
                severity="info",
                description="Initialized CampusIQ multi-college demo environment with 3 active colleges and trained ML models.",
            )
        )
        db.add(
            ActivityLog(
                user_id=super_admin.id,
                action="seed_demo_database",
                resource_type="system",
                details={"colleges": 3, "pending_requests": 2, "job_roles": len(job_roles)},
            )
        )

        db.commit()
        print("[OK] Successfully seeded CampusIQ fictional demo database.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
