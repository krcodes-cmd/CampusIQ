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
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class College(Base):
    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    code = Column(String(32), nullable=False, unique=True, index=True)
    official_email = Column(String(200), nullable=False)
    contact_number = Column(String(40), nullable=False)
    address = Column(Text, nullable=False)
    website = Column(String(255), nullable=True)
    university_affiliation = Column(String(200), nullable=False)
    registration_number = Column(String(120), nullable=False)
    college_type = Column(String(32), nullable=False)
    principal_name = Column(String(150), nullable=False)
    principal_email = Column(String(200), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("college_type IN ('Government', 'Private')", name="ck_colleges_type"),
    )

    departments = relationship("Department", back_populates="college", cascade="all, delete-orphan")
    courses = relationship("Course", back_populates="college", cascade="all, delete-orphan")
    admission_infos = relationship("CollegeAdmissionInfo", back_populates="college", cascade="all, delete-orphan")


class CollegeRegistrationRequest(Base):
    __tablename__ = "college_registration_requests"

    id = Column(Integer, primary_key=True, index=True)
    college_name = Column(String(200), nullable=False)
    official_email = Column(String(200), nullable=False)
    institutional_email = Column(String(200), nullable=False)
    contact_number = Column(String(40), nullable=False)
    address = Column(Text, nullable=False)
    website = Column(String(255), nullable=True)
    university_affiliation = Column(String(200), nullable=False)
    registration_details = Column(String(255), nullable=False)
    college_type = Column(String(32), nullable=False)
    principal_name = Column(String(150), nullable=False)
    principal_contact = Column(String(40), nullable=False)
    principal_email = Column(String(200), nullable=False)
    supporting_doc_path = Column(String(500), nullable=True)
    supporting_doc_name = Column(String(255), nullable=True)
    status = Column(String(32), nullable=False, default="pending", index=True)
    review_notes = Column(Text, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    approved_college_id = Column(Integer, ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("college_type IN ('Government', 'Private')", name="ck_reg_req_type"),
        CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_reg_req_status"),
    )


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    code = Column(String(32), nullable=False)
    head_name = Column(String(150), nullable=True)

    __table_args__ = (
        UniqueConstraint("college_id", "code", name="uq_department_college_code"),
    )

    college = relationship("College", back_populates="departments")
    courses = relationship("Course", back_populates="department")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(180), nullable=False)
    code = Column(String(32), nullable=False)
    duration_semesters = Column(Integer, nullable=False, default=8)
    annual_fee = Column(Float, nullable=False, default=85000.0)
    intake_capacity = Column(Integer, nullable=False, default=60)
    eligibility_criteria = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("college_id", "code", name="uq_course_college_code"),
    )

    college = relationship("College", back_populates="courses")
    department = relationship("Department", back_populates="courses")
    subjects = relationship("Subject", back_populates="course", cascade="all, delete-orphan")


class Semester(Base):
    __tablename__ = "semesters"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_number = Column(Integer, nullable=False)
    academic_year = Column(String(32), nullable=False)

    __table_args__ = (
        UniqueConstraint("college_id", "course_id", "semester_number", "academic_year", name="uq_semester_course"),
    )


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_number = Column(Integer, nullable=False)
    code = Column(String(32), nullable=False)
    name = Column(String(180), nullable=False)
    credits = Column(Integer, nullable=False, default=4)
    max_internal_marks = Column(Float, nullable=False, default=30.0)
    max_external_marks = Column(Float, nullable=False, default=70.0)

    __table_args__ = (
        UniqueConstraint("college_id", "code", name="uq_subject_college_code"),
        Index("ix_subject_college_sem", "college_id", "course_id", "semester_number"),
    )

    course = relationship("Course", back_populates="subjects")


class CollegeAdmissionInfo(Base):
    __tablename__ = "college_admission_information"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(40), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "category IN ('courses','eligibility','procedures','fees','documents','deadlines','scholarships','faq','contact')",
            name="ck_admission_info_category",
        ),
    )

    college = relationship("College", back_populates="admission_infos")
