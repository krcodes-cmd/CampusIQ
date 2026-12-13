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
    func,
)

from app.core.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(32), nullable=False, default="system")
    link = Column(String(255), nullable=True)
    is_read = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "category IN ('admission', 'academic_alert', 'announcement', 'placement', 'system')",
            name="ck_notif_category",
        ),
        Index("ix_notif_user_unread", "user_id", "is_read"),
    )


class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=True, index=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    target_role = Column(String(32), nullable=False, default="all")
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    priority = Column(String(20), nullable=False, default="normal")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("target_role IN ('all', 'student', 'faculty', 'placement_officer')", name="ck_ann_target"),
        CheckConstraint("priority IN ('normal', 'important', 'urgent')", name="ck_ann_priority"),
    )


class PerformancePrediction(Base):
    __tablename__ = "performance_predictions"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    predicted_next_score = Column(Float, nullable=False)
    predicted_grade_band = Column(String(32), nullable=False)
    failure_risk_prob = Column(Float, nullable=False)
    backlog_risk_prob = Column(Float, nullable=False)
    low_performance_risk_prob = Column(Float, nullable=False)
    overall_risk_level = Column(String(16), nullable=False)
    input_features = Column(JSON, nullable=False, default=dict)
    feature_drivers = Column(JSON, nullable=False, default=list)
    recommendations = Column(JSON, nullable=False, default=list)
    model_version = Column(String(80), nullable=False)
    disclaimer = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("overall_risk_level IN ('Low', 'Moderate', 'High')", name="ck_pred_risk_level"),
    )


class ModelMetadata(Base):
    __tablename__ = "model_metadata"

    id = Column(Integer, primary_key=True, index=True)
    model_key = Column(String(80), nullable=False, unique=True, index=True)
    model_name = Column(String(160), nullable=False)
    algorithm = Column(String(120), nullable=False)
    dataset_name = Column(String(200), nullable=False)
    dataset_source_url = Column(String(400), nullable=False)
    dataset_license = Column(String(100), nullable=False)
    features_used = Column(JSON, nullable=False, default=list)
    metrics = Column(JSON, nullable=False, default=dict)
    confusion_matrix = Column(JSON, nullable=True)
    train_samples = Column(Integer, nullable=False, default=0)
    test_samples = Column(Integer, nullable=False, default=0)
    limitations = Column(Text, nullable=False)
    artifact_path = Column(String(300), nullable=False)
    trained_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(120), nullable=False)
    resource_type = Column(String(80), nullable=False)
    resource_id = Column(String(64), nullable=True)
    details = Column(JSON, nullable=False, default=dict)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    event_type = Column(String(120), nullable=False)
    severity = Column(String(16), nullable=False, default="info")
    description = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("severity IN ('info', 'warning', 'critical')", name="ck_audit_severity"),
    )


class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), nullable=False, unique=True, index=True)
    value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
