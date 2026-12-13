from __future__ import annotations

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class AdmissionApplication(Base):
    __tablename__ = "admission_applications"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    applicant_name = Column(String(150), nullable=False)
    applicant_email = Column(String(200), nullable=False)
    applicant_phone = Column(String(40), nullable=False)
    date_of_birth = Column(String(32), nullable=False)
    gender = Column(String(32), nullable=False)
    address = Column(Text, nullable=False)
    previous_qualification = Column(String(150), nullable=False)
    previous_institution = Column(String(200), nullable=False)
    previous_percentage = Column(Float, nullable=False)
    entrance_score = Column(Float, nullable=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="pending", index=True)
    assigned_faculty_id = Column(Integer, ForeignKey("faculty.id", ondelete="SET NULL"), nullable=True, index=True)
    final_decision_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    final_decision_notes = Column(Text, nullable=True)
    final_decision_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'assigned', 'verified', 'needs_correction', 'approved', 'rejected')",
            name="ck_admission_app_status",
        ),
        Index("ix_admission_college_status", "college_id", "status"),
    )

    course = relationship("Course")
    documents = relationship("AdmissionDocument", back_populates="application", cascade="all, delete-orphan")
    verifications = relationship("AdmissionVerification", back_populates="application", cascade="all, delete-orphan")


class AdmissionDocument(Base):
    __tablename__ = "admission_documents"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(Integer, ForeignKey("admission_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type = Column(String(80), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    application = relationship("AdmissionApplication", back_populates="documents")


class AdmissionVerification(Base):
    __tablename__ = "admission_verifications"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(Integer, ForeignKey("admission_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    faculty_id = Column(Integer, ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True)
    verification_status = Column(String(32), nullable=False)
    feedback = Column(Text, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('verified', 'needs_correction', 'rejected_docs')",
            name="ck_admission_verif_status",
        ),
    )

    application = relationship("AdmissionApplication", back_populates="verifications")
