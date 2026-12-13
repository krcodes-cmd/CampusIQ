from tests.conftest import auth_headers


def test_ai_admission_chatbot_grounding_and_guardrail(client):
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")
    me = client.get("/api/auth/me", headers=st_headers).json()["user"]
    cid = me["college_id"]

    # Grounded college-specific question
    res_fees = client.post(
        "/api/admissions/chat",
        json={"college_id": cid, "question": "What are the tuition and hostel fees?"},
        headers=st_headers,
    )
    assert res_fees.status_code == 200
    body = res_fees.json()
    assert body["grounded"] is True
    assert "145,000" in body["answer"]
    assert len(body["sources"]) >= 1

    # Out-of-scope question must NOT hallucinate
    res_unk = client.post(
        "/api/admissions/chat",
        json={"college_id": cid, "question": "Can you recommend an Italian pasta recipe and Mars weather forecast?"},
        headers=st_headers,
    )
    assert res_unk.status_code == 200
    unk = res_unk.json()
    assert unk["grounded"] is False
    assert "not available" in unk["answer"].lower()


def test_full_admission_workflow_student_admin_faculty_admin(client):
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")
    ca_headers = auth_headers(client, "admin@apex.edu", "Admin@123")
    fac_headers = auth_headers(client, "faculty@apex.edu", "Faculty@123")

    me = client.get("/api/auth/me", headers=st_headers).json()["user"]
    cid = me["college_id"]
    courses = client.get(f"/api/admissions/info/{cid}", headers=st_headers).json()["courses"]
    course_id = courses[0]["id"]

    # 1. Student submits application with valid PDF upload
    sub = client.post(
        "/api/admissions/applications",
        data={
            "applicant_name": "Test Applicant Workflow",
            "applicant_email": "workflow@apex.edu",
            "applicant_phone": "+91-90000-12345",
            "date_of_birth": "2006-01-15",
            "gender": "Female",
            "address": "Bengaluru",
            "previous_qualification": "Class 12 PCM",
            "previous_institution": "Test High School",
            "previous_percentage": "91.5",
            "entrance_score": "92.0",
            "course_id": str(course_id),
            "document_type": "Class 12 Marksheet",
        },
        files={"document": ("marksheet.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
        headers=st_headers,
    )
    assert sub.status_code == 201
    app_id = sub.json()["id"]

    # 2. College Admin assigns to Faculty
    fac_me = client.get("/api/auth/me", headers=fac_headers).json()["user"]
    fac_id = fac_me["faculty_profile"]["id"]
    asg = client.post(
        f"/api/admissions/applications/{app_id}/assign",
        json={"faculty_id": fac_id},
        headers=ca_headers,
    )
    assert asg.status_code == 200
    assert asg.json()["status"] == "assigned"

    # 3. Faculty verifies documents (cannot make final decision)
    ver = client.post(
        f"/api/admissions/applications/{app_id}/verify",
        json={"verification_status": "verified", "feedback": "Transcript verified cleanly."},
        headers=fac_headers,
    )
    assert ver.status_code == 200
    assert ver.json()["status"] == "verified"

    bad_dec = client.post(
        f"/api/admissions/applications/{app_id}/decision",
        json={"decision": "approved", "notes": "Attempt"},
        headers=fac_headers,
    )
    assert bad_dec.status_code == 403

    # 4. College Admin issues final approval
    dec = client.post(
        f"/api/admissions/applications/{app_id}/decision",
        json={"decision": "approved", "notes": "Merit admission approved."},
        headers=ca_headers,
    )
    assert dec.status_code == 200
    assert dec.json()["status"] == "approved"
