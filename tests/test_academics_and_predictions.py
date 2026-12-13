from datetime import date
from tests.conftest import auth_headers


def test_academics_attendance_marks_and_ml_predictions(client):
    fac_headers = auth_headers(client, "faculty@apex.edu", "Faculty@123")
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")

    me = client.get("/api/auth/me", headers=st_headers).json()["user"]
    sid = me["student_profile"]["id"]

    subjects = client.get("/api/academics/subjects", headers=fac_headers).json()["subjects"]
    subj = subjects[0]

    # Mark bulk attendance
    att = client.post(
        "/api/academics/attendance/bulk",
        json={
            "subject_id": subj["id"],
            "date": date.today().isoformat(),
            "records": [{"student_id": sid, "status": "present"}],
        },
        headers=fac_headers,
    )
    assert att.status_code == 200

    # Upsert marks
    mk = client.post(
        "/api/academics/marks",
        json={
            "student_id": sid,
            "subject_id": subj["id"],
            "semester_number": subj["semester_number"],
            "internal_marks": 27.0,
            "external_marks": 62.0,
        },
        headers=fac_headers,
    )
    assert mk.status_code == 200
    assert mk.json()["grade"] in ("O", "A+", "A", "B+", "B", "C", "F")

    # Run real ML prediction on student
    pred = client.post(f"/api/predictions/predict/{sid}", headers=st_headers)
    assert pred.status_code == 200
    p = pred.json()["prediction"]
    assert 0.0 <= p["predicted_next_score"] <= 10.0
    assert p["overall_risk_level"] in ("Low", "Moderate", "High")
    assert "not a guaranteed academic outcome" in p["disclaimer"].lower()

    # Check real trained model metadata endpoint
    meta = client.get("/api/predictions/models/metadata", headers=st_headers)
    assert meta.status_code == 200
    models = meta.json()["models"]
    assert len(models) == 4
    keys = {m["model_key"] for m in models}
    assert {"higher_ed_outcome_rf", "higher_ed_outcome_mlp", "higher_ed_next_sem_reg", "attendance_performance_models"} <= keys
