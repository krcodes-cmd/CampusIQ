from tests.conftest import auth_headers


def test_login_logout_and_revoked_token_rejected(client):
    res = client.post("/api/auth/login", json={"email": "student@apex.edu", "password": "Student@123"})
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["role"] == "student"
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200

    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200

    # Revoked token must now be rejected
    me_after = client.get("/api/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_password_change_and_reset_workflow(client):
    headers = auth_headers(client, "student2@apex.edu", "Student@123")
    res = client.post(
        "/api/auth/change-password",
        json={"current_password": "Student@123", "new_password": "NewStudent@456"},
        headers=headers,
    )
    assert res.status_code == 200

    # Verify new password works and old fails
    bad = client.post("/api/auth/login", json={"email": "student2@apex.edu", "password": "Student@123"})
    assert bad.status_code == 401

    # Forgot + reset password workflow back to original demo password
    fp = client.post("/api/auth/forgot-password", json={"email": "student2@apex.edu"})
    assert fp.status_code == 200
    token = fp.json()["reset_token"]
    assert token

    rp = client.post("/api/auth/reset-password", json={"token": token, "new_password": "Student@123"})
    assert rp.status_code == 200

    ok = client.post("/api/auth/login", json={"email": "student2@apex.edu", "password": "Student@123"})
    assert ok.status_code == 200


def test_rbac_boundaries(client):
    ca_headers = auth_headers(client, "admin@apex.edu", "Admin@123")
    fac_headers = auth_headers(client, "faculty@apex.edu", "Faculty@123")
    po_headers = auth_headers(client, "placement@apex.edu", "Placement@123")
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")

    # College Admin cannot create user accounts (Super Admin only)
    res = client.post(
        "/api/super-admin/users",
        json={
            "full_name": "Unauthorized User",
            "email": "unauth@apex.edu",
            "password": "Password@123",
            "role": "student",
            "college_id": 1,
        },
        headers=ca_headers,
    )
    assert res.status_code == 403

    # Placement Officer cannot access Super Admin or mark attendance/marks
    assert client.get("/api/super-admin/dashboard", headers=po_headers).status_code == 403
    assert client.get("/api/admissions/dashboard", headers=po_headers).status_code == 403

    # Faculty cannot approve/reject final admission applications
    apps = client.get("/api/admissions/applications", headers=fac_headers).json()["applications"]
    if apps:
        dec = client.post(
            f"/api/admissions/applications/{apps[0]['id']}/decision",
            json={"decision": "approved", "notes": "Forbidden"},
            headers=fac_headers,
        )
        assert dec.status_code == 403

    # Student cannot access College Admin or Faculty routes
    assert client.get("/api/college-admin/dashboard", headers=st_headers).status_code == 403
    assert client.get("/api/academics/students", headers=st_headers).status_code == 403
