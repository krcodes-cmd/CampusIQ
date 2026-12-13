from tests.conftest import auth_headers


def test_notifications_and_role_announcements(client):
    ca_headers = auth_headers(client, "admin@apex.edu", "Admin@123")
    st_headers = auth_headers(client, "student@apex.edu", "Student@123")

    # Publish student announcement as AIT College Admin
    ann = client.post(
        "/api/announcements",
        json={
            "title": "Pytest Notification Verification",
            "content": "Testing tenant-isolated PostgreSQL notification delivery.",
            "target_role": "student",
            "priority": "important",
        },
        headers=ca_headers,
    )
    assert ann.status_code == 201

    # Verify AIT student received unread notification and can mark it read
    notifs_res = client.get("/api/notifications", headers=st_headers)
    assert notifs_res.status_code == 200
    notifs = notifs_res.json()["notifications"]
    matched = next((n for n in notifs if "Pytest Notification Verification" in n["title"]), None)
    assert matched is not None

    mark = client.patch(f"/api/notifications/{matched['id']}/read", headers=st_headers)
    assert mark.status_code == 200
