from __future__ import annotations

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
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


class JobRole(Base):
    __tablename__ = "job_roles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(120), nullable=False, unique=True, index=True)
    branch = Column(String(64), nullable=False, index=True)
    industry = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, nullable=False, default=list)
    preferred_skills = Column(JSON, nullable=False, default=list)
    skill_levels = Column(JSON, nullable=False, default=dict)
    recommended_courses = Column(JSON, nullable=False, default=list)
    recommended_certifications = Column(JSON, nullable=False, default=list)
    experience_level = Column(String(64), nullable=False, default="Entry-Level / Graduate")

    __table_args__ = (
        CheckConstraint("branch IN ('Computer Science / IT', 'Other Engineering')", name="ck_job_role_branch"),
    )


class CareerSkill(Base):
    __tablename__ = "career_skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    category = Column(String(80), nullable=False)
    branch = Column(String(80), nullable=False)
    description = Column(Text, nullable=True)


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(16), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    extracted_text = Column(Text, nullable=False, default="")
    is_readable = Column(Boolean, nullable=False, default=True)
    parse_warning = Column(Text, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    analyses = relationship("ResumeAnalysis", back_populates="resume", cascade="all, delete-orphan")


class ResumeAnalysis(Base):
    __tablename__ = "resume_analysis"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    job_role_id = Column(Integer, ForeignKey("job_roles.id", ondelete="SET NULL"), nullable=True, index=True)
    ats_score = Column(Float, nullable=False, default=0.0)
    quality_score = Column(Float, nullable=False, default=0.0)
    skill_match_score = Column(Float, nullable=True)
    score_breakdown = Column(JSON, nullable=False, default=dict)
    extracted_skills = Column(JSON, nullable=False, default=list)
    education = Column(JSON, nullable=False, default=list)
    projects = Column(JSON, nullable=False, default=list)
    experience = Column(JSON, nullable=False, default=list)
    certifications = Column(JSON, nullable=False, default=list)
    grammar_feedback = Column(JSON, nullable=False, default=list)
    formatting_feedback = Column(JSON, nullable=False, default=list)
    strengths = Column(JSON, nullable=False, default=list)
    weaknesses = Column(JSON, nullable=False, default=list)
    missing_keywords = Column(JSON, nullable=False, default=list)
    suggestions = Column(JSON, nullable=False, default=list)
    analyzed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    resume = relationship("Resume", back_populates="analyses")
    job_role = relationship("JobRole")


class CareerRecommendation(Base):
    __tablename__ = "career_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    job_role_id = Column(Integer, ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    match_score = Column(Float, nullable=False)
    skill_score = Column(Float, nullable=False)
    interest_score = Column(Float, nullable=False)
    education_score = Column(Float, nullable=False)
    rationale = Column(Text, nullable=False)
    possessed_skills = Column(JSON, nullable=False, default=list)
    missing_skills = Column(JSON, nullable=False, default=list)
    skill_gaps = Column(JSON, nullable=False, default=list)
    recommended_courses = Column(JSON, nullable=False, default=list)
    recommended_certifications = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    job_role = relationship("JobRole")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    branch = Column(String(64), nullable=False, index=True)
    category = Column(String(32), nullable=False, index=True)
    subject = Column(String(120), nullable=False, index=True)
    topic = Column(String(120), nullable=False, index=True)
    difficulty = Column(String(16), nullable=False, index=True)
    job_role_title = Column(String(120), nullable=False, index=True)
    question = Column(Text, nullable=False)
    sample_answer = Column(Text, nullable=False)
    key_points = Column(JSON, nullable=False, default=list)

    __table_args__ = (
        CheckConstraint("category IN ('Common', 'Technical', 'HR')", name="ck_iq_category"),
        CheckConstraint("difficulty IN ('Easy', 'Medium', 'Hard')", name="ck_iq_difficulty"),
        Index("ix_iq_filters", "branch", "category", "difficulty"),
    )


class InterviewPracticeLog(Base):
    __tablename__ = "interview_practice_logs"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False, index=True)
    is_practiced = Column(Boolean, nullable=False, default=False)
    is_bookmarked = Column(Boolean, nullable=False, default=False)
    confidence_level = Column(Integer, nullable=False, default=3)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("student_id", "question_id", name="uq_iq_practice_student_question"),
    )


class PlacementDrive(Base):
    __tablename__ = "placement_drives"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    company_name = Column(String(160), nullable=False)
    job_role_title = Column(String(120), nullable=False)
    package_lpa = Column(Float, nullable=False)
    min_cgpa = Column(Float, nullable=False, default=6.0)
    eligible_branches = Column(JSON, nullable=False, default=list)
    drive_date = Column(Date, nullable=False)
    application_deadline = Column(Date, nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(24), nullable=False, default="upcoming")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("status IN ('upcoming', 'ongoing', 'completed')", name="ck_drive_status"),
    )
