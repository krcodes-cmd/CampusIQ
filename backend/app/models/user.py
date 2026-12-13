from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(40), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "name IN ('super_admin', 'college_admin', 'faculty', 'placement_officer', 'student')",
            name="ck_roles_name",
        ),
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(200), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    phone = Column(String(40), nullable=True)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    role = relationship("Role")
    college = relationship("College")
    student_profile = relationship("Student", back_populates="user", uselist=False)
    faculty_profile = relationship("Faculty", back_populates="user", uselist=False)
    placement_profile = relationship("PlacementOfficer", back_populates="user", uselist=False)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    jti = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(128), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True)
    enrollment_number = Column(String(64), nullable=False)
    current_semester = Column(Integer, nullable=False, default=1)
    admission_year = Column(Integer, nullable=False, default=2023)
    cgpa = Column(Float, nullable=False, default=7.5)
    attendance_percentage = Column(Float, nullable=False, default=85.0)
    previous_backlogs = Column(Integer, nullable=False, default=0)
    study_hours_per_week = Column(Float, nullable=False, default=12.0)
    skills = Column(JSON, nullable=False, default=list)
    interests = Column(JSON, nullable=False, default=list)
    bio = Column(Text, nullable=True)
    linkedin_url = Column(String(255), nullable=True)
    github_url = Column(String(255), nullable=True)
    placement_eligible = Column(Boolean, nullable=False, default=True)
    placement_status = Column(String(40), nullable=False, default="seeking")

    __table_args__ = (
        UniqueConstraint("college_id", "enrollment_number", name="uq_student_college_enrollment"),
        Index("ix_students_college_dept", "college_id", "department_id"),
    )

    user = relationship("User", back_populates="student_profile")
    department = relationship("Department")
    course = relationship("Course")


class Faculty(Base):
    __tablename__ = "faculty"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    employee_id = Column(String(64), nullable=False)
    designation = Column(String(120), nullable=False, default="Assistant Professor")
    specialization = Column(String(200), nullable=True)

    __table_args__ = (
        UniqueConstraint("college_id", "employee_id", name="uq_faculty_college_emp"),
    )

    user = relationship("User", back_populates="faculty_profile")
    department = relationship("Department")


class PlacementOfficer(Base):
    __tablename__ = "placement_officers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_id = Column(String(64), nullable=False)
    designation = Column(String(120), nullable=False, default="Training & Placement Officer")
    office_contact = Column(String(40), nullable=True)

    __table_args__ = (
        UniqueConstraint("college_id", "employee_id", name="uq_po_college_emp"),
    )

    user = relationship("User", back_populates="placement_profile")


class FacultyStudentAssignment(Base):
    __tablename__ = "faculty_student_assignments"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    faculty_id = Column(Integer, ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("faculty_id", "student_id", name="uq_faculty_student"),
    )
