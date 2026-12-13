from tests.conftest import auth_headers


def test_cross_college_isolation(client):
    ait_admin = auth_headers(client, "admin@apex.edu", "Admin@123")
    nec_admin = auth_headers(client, "admin@nec.edu", "Admin@123")
    ait_student = auth_headers(client, "student@apex.edu", "Student@123")
    nec_student = auth_headers(client, "student@nec.edu", "Student@123")

    nec_students = client.get("/api/academics/students", headers=nec_admin).json()["students"]
    assert len(nec_students) > 0
    nec_student_id = nec_students[0]["id"]
    nec_college_id = nec_students[0]["college_id"]

    # AIT Admin must get 403 accessing NEC student records, predictions, or admission info
    assert client.get(f"/api/academics/students/{nec_student_id}", headers=ait_admin).status_code == 403
    assert client.get(f"/api/predictions/student/{nec_student_id}", headers=ait_admin).status_code == 403
    assert client.get(f"/api/admissions/info/{nec_college_id}", headers=ait_admin).status_code == 403

    # AIT Student cannot query NEC's AI Admission Chatbot
    chat_res = client.post(
        "/api/admissions/chat",
        json={"college_id": nec_college_id, "question": "What are the tuition fees?"},
        headers=ait_student,
    )
    assert chat_res.status_code == 403

    # NEC Student cannot view AIT admission applications or resumes
    ait_apps = client.get("/api/admissions/applications", headers=ait_admin).json()["applications"]
    assert len(ait_apps) > 0
    assert client.get(f"/api/admissions/applications/{ait_apps[0]['id']}", headers=nec_student).status_code == 403

    ait_resumes = client.get("/api/resumes", headers=ait_admin).json()["resumes"]
    assert len(ait_resumes) > 0
    assert client.get(f"/api/resumes/{ait_resumes[0]['id']}/download", headers=nec_admin).status_code == 403


def test_student_cannot_access_peer_student_in_same_college(client):
    ait_admin = auth_headers(client, "admin@apex.edu", "Admin@123")
    ait_student1 = auth_headers(client, "student@apex.edu", "Student@123")

    me = client.get("/api/auth/me", headers=ait_student1).json()["user"]
    my_student_id = me["student_profile"]["id"]

    all_ait = client.get("/api/academics/students", headers=ait_admin).json()["students"]
    peer = next(s for s in all_ait if s["id"] != my_student_id)

    assert client.get(f"/api/academics/students/{peer['id']}", headers=ait_student1).status_code == 403
    assert client.get(f"/api/predictions/student/{peer['id']}", headers=ait_student1).status_code == 403
