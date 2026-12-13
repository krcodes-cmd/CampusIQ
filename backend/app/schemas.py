from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=40)
    bio: Optional[str] = Field(default=None, max_length=1000)
    linkedin_url: Optional[str] = Field(default=None, max_length=255)
    github_url: Optional[str] = Field(default=None, max_length=255)
    study_hours_per_week: Optional[float] = Field(default=None, ge=0, le=80)
    interests: Optional[List[str]] = None


class CollegeReviewRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    review_notes: Optional[str] = None
    college_code: Optional[str] = Field(default=None, min_length=2, max_length=16)


class CollegeUpdateRequest(BaseModel):
    name: Optional[str] = None
    contact_number: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    principal_name: Optional[str] = None
    principal_email: Optional[EmailStr] = None
    is_active: Optional[bool] = None


class CreateUserRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: Optional[str] = None
    role: str = Field(pattern="^(college_admin|faculty|placement_officer|student)$")
    college_id: int
    department_id: Optional[int] = None
    course_id: Optional[int] = None
    enrollment_number: Optional[str] = None
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    specialization: Optional[str] = None
    current_semester: Optional[int] = Field(default=1, ge=1, le=12)
    admission_year: Optional[int] = Field(default=2024, ge=2015, le=2030)


class UpdateUserRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class SystemConfigRequest(BaseModel):
    key: str = Field(min_length=2, max_length=100)
    value: str
    description: Optional[str] = None


class AdmissionInfoCreateRequest(BaseModel):
    category: str = Field(
        pattern="^(courses|eligibility|procedures|fees|documents|deadlines|scholarships|faq|contact)$"
    )
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=10)


class AdmissionChatRequest(BaseModel):
    college_id: int
    question: str = Field(min_length=2, max_length=800)


class AssignAdmissionRequest(BaseModel):
    faculty_id: int


class VerifyAdmissionRequest(BaseModel):
    verification_status: str = Field(pattern="^(verified|needs_correction|rejected_docs)$")
    feedback: str = Field(min_length=5, max_length=1500)


class FinalAdmissionDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    notes: Optional[str] = None


class AssignFacultyStudentRequest(BaseModel):
    faculty_id: int
    student_id: int


class AttendanceEntry(BaseModel):
    student_id: int
    status: str = Field(pattern="^(present|absent|late)$")


class BulkAttendanceRequest(BaseModel):
    subject_id: int
    date: date
    records: List[AttendanceEntry]


class AcademicRecordUpsertRequest(BaseModel):
    student_id: int
    subject_id: int
    semester_number: int = Field(ge=1, le=12)
    internal_marks: float = Field(ge=0, le=100)
    external_marks: float = Field(ge=0, le=100)


class AssignmentCreateRequest(BaseModel):
    subject_id: int
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    due_date: datetime
    max_score: float = Field(default=20.0, gt=0, le=100)


class AssignmentSubmitRequest(BaseModel):
    submission_text: str = Field(min_length=3)


class AssignmentGradeRequest(BaseModel):
    score: float = Field(ge=0, le=100)
    feedback: Optional[str] = None


class PerformanceSimulateRequest(BaseModel):
    previous_cgpa: float = Field(ge=0, le=10)
    prev_semester_sgpa: float = Field(ge=0, le=10)
    latest_semester_sgpa: float = Field(ge=0, le=10)
    attendance_percentage: float = Field(ge=0, le=100)
    internal_marks_pct: float = Field(ge=0, le=100)
    assignment_score_pct: float = Field(ge=0, le=100)
    previous_backlogs: int = Field(ge=0, le=20)
    study_hours_per_week: float = Field(ge=0, le=60)
    current_semester: int = Field(default=4, ge=1, le=10)


class ResumeAnalyzeRequest(BaseModel):
    job_role_id: Optional[int] = None


class SkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    level: int = Field(default=3, ge=1, le=5)


class CareerProfileUpdateRequest(BaseModel):
    skills: List[SkillInput]
    interests: List[str]
    student_id: Optional[int] = None


class InterviewPracticeRequest(BaseModel):
    is_practiced: Optional[bool] = None
    is_bookmarked: Optional[bool] = None
    confidence_level: Optional[int] = Field(default=None, ge=1, le=5)


class PlacementDriveCreateRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=160)
    job_role_title: str = Field(min_length=2, max_length=120)
    package_lpa: float = Field(gt=0, le=200)
    min_cgpa: float = Field(ge=0, le=10)
    eligible_branches: List[str]
    drive_date: date
    application_deadline: date
    description: str = Field(min_length=10)
    status: str = Field(default="upcoming", pattern="^(upcoming|ongoing|completed)$")


class AnnouncementCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=5)
    target_role: str = Field(default="all", pattern="^(all|student|faculty|placement_officer)$")
    department_id: Optional[int] = None
    priority: str = Field(default="normal", pattern="^(normal|important|urgent)$")
