# CampusIQ Technical Architecture

## 1. Multi-Tenant Data Isolation
Every tenant-owned table (`departments`, `courses`, `semesters`, `subjects`, `college_admission_information`, `students`, `faculty`, `placement_officers`, `faculty_student_assignments`, `academic_records`, `semester_results`, `attendance`, `assignments`, `assignment_submissions`, `admission_applications`, `admission_documents`, `admission_verifications`, `resumes`, `resume_analysis`, `career_recommendations`, `placement_drives`, `notifications`, `announcements`, `performance_predictions`, `activity_logs`, `audit_logs`) carries a foreign-key `college_id` referencing `colleges.id`.

Isolation is enforced in the FastAPI dependency and service layers (`backend/app/core/dependencies.py`):
- `get_current_user()` verifies JWT signature, server-side `user_sessions` revocation status, user `is_active`, and tenant `college.is_active`.
- `assert_college_access(user, target_college_id)` rejects any cross-tenant read/write with `HTTP 403 Forbidden` (unless `user.role.name == 'super_admin'`).
- `assert_student_record_access(db, user, student)` enforces tenant boundary plus role granularity: students access only their own `student_id`, and faculty access only students mapped in `faculty_student_assignments`.

## 2. Authentication & Security Flow
- Passwords hashed with `bcrypt` (12 salt rounds).
- Short-lived HS256 access tokens (`jti` tracked in `user_sessions` so `/api/auth/logout` revokes tokens immediately server-side) + refresh tokens.
- File uploads validated by extension whitelist, 5 MB limit, filename sanitization, and canonical path traversal guard (`save_validated_upload` / `resolve_upload_path`).

## 3. AI / ML Pipeline Separation
- Public UCI datasets (`datasets/uci_dropout_success/`, `datasets/uci_student_performance/`) are kept strictly separate from fictional PostgreSQL demo records (`database/seed_demo.py`).
- Trained model pipelines (`models/*.joblib`, `models/*.pt`) and measured metrics (`models/model_metrics.json`) are loaded at API startup and synchronized into `model_metadata`.

## 4. Excluded Scope
- **Personalized Learning Path Generator** is intentionally omitted per official scope decision. Modular router registration in `backend/app/main.py` and route config in `frontend/src/App.jsx` allow clean future addition without refactoring existing modules.
