import uuid
from tests.conftest import auth_headers


def test_college_registration_approval_and_user_provisioning(client):
    uid = uuid.uuid4().hex[:6]
    # 1. Public college registration enters pending status
    reg_res = client.post(
        "/api/public/college-registrations",
        data={
            "college_name": f"Test Horizon Tech {uid}",
            "official_email": f"info-{uid}@testtech.edu",
            "institutional_email": f"reg-{uid}@testtech.edu",
            "contact_number": "+91-99999-11111",
            "address": "100 Test Park, Bengaluru",
            "website": "https://testtech.edu",
            "university_affiliation": "Test Technical University",
            "registration_details": f"AICTE-TST-{uid}",
            "college_type": "Private",
            "principal_name": "Dr. Test Principal",
            "principal_contact": "+91-99999-22222",
            "principal_email": f"principal-{uid}@testtech.edu",
        },
        files={"supporting_document": ("affiliation.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
    )
    assert reg_res.status_code == 201
    req_id = reg_res.json()["id"]
    assert reg_res.json()["status"] == "pending"

    sa_headers = auth_headers(client, "superadmin@campusiq.edu", "SuperAdmin@123")
    rev = client.post(
        f"/api/super-admin/college-requests/{req_id}/review",
        json={"decision": "approved", "review_notes": "Verified", "college_code": f"T{uid[:4].upper()}"},
        headers=sa_headers,
    )
    assert rev.status_code == 200
    college_id = rev.json()["approved_college_id"]
    assert college_id is not None

    # 2. Super Admin provisions College Admin for newly approved college
    ca_email = f"admin-{uid}@testtech.edu"
    create_res = client.post(
        "/api/super-admin/users",
        json={
            "full_name": "Test College Admin",
            "email": ca_email,
            "password": "TestPassword@123",
            "role": "college_admin",
            "college_id": college_id,
        },
        headers=sa_headers,
    )
    assert create_res.status_code == 201
    new_user_id = create_res.json()["id"]

    # New admin can log in
    ca_login = client.post("/api/auth/login", json={"email": ca_email, "password": "TestPassword@123"})
    assert ca_login.status_code == 200

    # Deactivate user & verify login blocked, then deactivate test college cleanly
    deact = client.patch(f"/api/super-admin/users/{new_user_id}", json={"is_active": False}, headers=sa_headers)
    assert deact.status_code == 200
    blocked_login = client.post("/api/auth/login", json={"email": ca_email, "password": "TestPassword@123"})
    assert blocked_login.status_code == 403

    client.patch(f"/api/super-admin/colleges/{college_id}", json={"is_active": False}, headers=sa_headers)
