# CampusIQ PostgreSQL Relational Schema Overview

All tables are managed via Alembic (`backend/alembic/versions/0001_initial_initial_schema.py`).

## Entity Groups
- **Tenancy & Institutional Structure**: `colleges`, `college_registration_requests`, `departments`, `courses`, `semesters`, `subjects`, `college_admission_information`
- **Identity & RBAC**: `roles`, `users`, `user_sessions`, `password_reset_tokens`, `students`, `faculty`, `placement_officers`, `faculty_student_assignments`
- **Module 1 (Admissions)**: `admission_applications`, `admission_documents`, `admission_verifications`
- **Module 2 (Academics)**: `academic_records`, `semester_results`, `attendance`, `assignments`, `assignment_submissions`
- **Module 3 (ML Performance)**: `performance_predictions`, `model_metadata`
- **Modules 4, 5, 6 & Placements**: `job_roles`, `career_skills`, `resumes`, `resume_analysis`, `career_recommendations`, `interview_questions`, `interview_practice_logs`, `placement_drives`
- **Platform Governance & Messaging**: `notifications`, `announcements`, `activity_logs`, `audit_logs`, `system_config`
