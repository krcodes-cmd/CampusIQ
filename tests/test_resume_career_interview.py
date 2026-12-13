from tests.conftest import auth_headers


def test_resume_upload_analysis_and_invalid_rejection(client):
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")

    roles = client.get("/api/resumes/job-roles", headers=st_headers).json()["job_roles"]
    assert len(roles) == 20
    ml_role = next(r for r in roles if r["title"] == "Machine Learning Engineer")

    # Reject invalid extension
    bad = client.post(
        "/api/resumes/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        headers=st_headers,
    )
    assert bad.status_code == 400

    # Valid TXT resume upload + analysis against predefined job role
    resume_text = (
        "Aarav Sharma\nEmail: student@apex.edu | Phone: +91-98500-10001\n"
        "GitHub: github.com/ait-dev-1 | LinkedIn: linkedin.com/in/ait-1\n"
        "EDUCATION\nB.Tech Computer Science & Engineering, CGPA 9.1\n"
        "TECHNICAL SKILLS\nPython, Scikit-learn, PyTorch, Pandas, NumPy, Machine Learning, SQL, Docker, Git\n"
        "PROJECTS\n- Developed ML prediction pipeline improving validation accuracy by 18% on 4,400 records.\n"
        "EXPERIENCE\n- ML Engineering Intern: Built FastAPI inference endpoints serving 500 requests/min.\n"
        "CERTIFICATIONS\n- Machine Learning Specialization\n"
    ).encode("utf-8")

    ok = client.post(
        "/api/resumes/upload",
        data={"job_role_id": str(ml_role["id"])},
        files={"file": ("aarav_test_resume.txt", resume_text, "text/plain")},
        headers=st_headers,
    )
    assert ok.status_code == 201
    analysis = ok.json()["analysis"]
    assert analysis["ats_score"] >= 70
    assert analysis["skill_match_score"] >= 75
    assert "Python" in analysis["extracted_skills"]


def test_career_recommendations_and_interview_assistant(client):
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")

    # Update career profile & get explainable recommendations
    rec_res = client.put(
        "/api/career/profile",
        json={
            "skills": [
                {"name": "Python", "level": 5},
                {"name": "PyTorch", "level": 4},
                {"name": "Scikit-learn", "level": 4},
                {"name": "FastAPI", "level": 4},
                {"name": "Docker", "level": 3},
            ],
            "interests": ["Machine Learning", "Artificial Intelligence", "NLP"],
        },
        headers=st_headers,
    )
    assert rec_res.status_code == 200
    recs = rec_res.json()["recommendations"]
    assert len(recs) >= 3
    assert recs[0]["rationale"]
    assert isinstance(recs[0]["skill_gaps"], list)

    # Interview filters & question bank
    flt = client.get("/api/interview/filters", headers=st_headers)
    assert flt.status_code == 200
    assert "Computer Science / IT" in flt.json()["branches"]
    assert "Mechanical" in flt.json()["branches"]

    qs = client.get("/api/interview/questions?branch=Computer+Science+%2F+IT&category=Technical", headers=st_headers)
    assert qs.status_code == 200
    items = qs.json()["questions"]
    assert len(items) > 0
    qid = items[0]["id"]

    pr = client.post(
        f"/api/interview/practice/{qid}",
        json={"is_practiced": True, "is_bookmarked": True},
        headers=st_headers,
    )
    assert pr.status_code == 200
    assert pr.json()["is_practiced"] is True
