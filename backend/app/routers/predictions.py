from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import assert_student_record_access, get_current_user, log_activity, require_roles
from app.models.system import ModelMetadata, PerformancePrediction
from app.models.user import Faculty, FacultyStudentAssignment, Student, User
from app.schemas import PerformanceSimulateRequest
from app.services.performance_ml import (
    get_model_metrics_report,
    predict_and_save_for_student,
    run_prediction_inference,
)

router = APIRouter(prefix="/api/predictions", tags=["Module 3: Student Performance Prediction"])


def _serialize_prediction(pred: PerformancePrediction) -> dict:
    return {
        "id": pred.id,
        "student_id": pred.student_id,
        "predicted_next_score": pred.predicted_next_score,
        "predicted_grade_band": pred.predicted_grade_band,
        "failure_risk_prob": pred.failure_risk_prob,
        "backlog_risk_prob": pred.backlog_risk_prob,
        "low_performance_risk_prob": pred.low_performance_risk_prob,
        "overall_risk_level": pred.overall_risk_level,
        "input_features": pred.input_features,
        "feature_drivers": pred.feature_drivers,
        "recommendations": pred.recommendations,
        "model_version": pred.model_version,
        "disclaimer": pred.disclaimer,
        "created_at": pred.created_at.isoformat(),
    }


@router.get("/models/metadata")
def get_trained_models_metadata(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(ModelMetadata).order_by(ModelMetadata.id.asc()).all()
    if rows:
        return {
            "models": [
                {
                    "model_key": m.model_key,
                    "model_name": m.model_name,
                    "algorithm": m.algorithm,
                    "dataset_name": m.dataset_name,
                    "dataset_source_url": m.dataset_source_url,
                    "dataset_license": m.dataset_license,
                    "features_used": m.features_used,
                    "metrics": m.metrics,
                    "confusion_matrix": m.confusion_matrix,
                    "train_samples": m.train_samples,
                    "test_samples": m.test_samples,
                    "limitations": m.limitations,
                    "trained_at": m.trained_at.isoformat() if m.trained_at else None,
                }
                for m in rows
            ]
        }
    return get_model_metrics_report()


@router.post("/predict/{student_id}")
def generate_student_prediction(
    student_id: int,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "student")),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    assert_student_record_access(db, current_user, student)

    pred = predict_and_save_for_student(db, student, notify_on_high_risk=True)
    log_activity(db, user=current_user, action="run_ml_prediction", resource_type="prediction", resource_id=pred.id)
    db.commit()
    db.refresh(pred)
    return {"prediction": _serialize_prediction(pred)}


@router.post("/simulate")
def simulate_performance_prediction(
    payload: PerformanceSimulateRequest,
    current_user: User = Depends(get_current_user),
):
    result = run_prediction_inference(payload.model_dump())
    return {"simulation": result}


@router.get("/student/{student_id}")
def get_student_predictions(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found.")
    assert_student_record_access(db, current_user, student)

    preds = (
        db.query(PerformancePrediction)
        .filter(PerformancePrediction.student_id == student.id)
        .order_by(PerformancePrediction.created_at.desc())
        .limit(10)
        .all()
    )
    return {"predictions": [_serialize_prediction(p) for p in preds]}


@router.get("/college-risk-summary")
def get_college_risk_summary(
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty", "placement_officer")),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(joinedload(Student.user), joinedload(Student.department))
    if current_user.role.name != "super_admin":
        q = q.filter(Student.college_id == current_user.college_id)
    if current_user.role.name == "faculty":
        fac = current_user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == current_user.id).first()
        if fac:
            ids = [
                r.student_id
                for r in db.query(FacultyStudentAssignment).filter(FacultyStudentAssignment.faculty_id == fac.id).all()
            ]
            q = q.filter(Student.id.in_(ids)) if ids else q.filter(Student.id == -1)

    students = q.all()
    summary = []
    risk_counts = {"Low": 0, "Moderate": 0, "High": 0}
    for st in students:
        latest = (
            db.query(PerformancePrediction)
            .filter(PerformancePrediction.student_id == st.id)
            .order_by(PerformancePrediction.created_at.desc())
            .first()
        )
        if latest:
            risk_counts[latest.overall_risk_level] = risk_counts.get(latest.overall_risk_level, 0) + 1
            summary.append(
                {
                    "student_id": st.id,
                    "student_name": st.user.full_name,
                    "enrollment_number": st.enrollment_number,
                    "department": st.department.code if st.department else None,
                    "cgpa": st.cgpa,
                    "attendance": st.attendance_percentage,
                    "predicted_next_score": latest.predicted_next_score,
                    "failure_risk_prob": latest.failure_risk_prob,
                    "backlog_risk_prob": latest.backlog_risk_prob,
                    "overall_risk_level": latest.overall_risk_level,
                    "created_at": latest.created_at.isoformat(),
                }
            )
    summary.sort(key=lambda x: x["failure_risk_prob"], reverse=True)
    return {"risk_counts": risk_counts, "students": summary}
