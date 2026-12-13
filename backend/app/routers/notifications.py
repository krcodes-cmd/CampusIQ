from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, log_activity, require_roles
from app.models.system import Announcement, Notification
from app.models.user import Role, User
from app.schemas import AnnouncementCreateRequest
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api", tags=["Notifications & Announcements"])


@router.get("/notifications")
def list_my_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    rows = q.order_by(Notification.created_at.desc()).limit(60).all()
    unread = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .scalar()
        or 0
    )
    return {
        "unread_count": int(unread),
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "link": n.link,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ],
    }


@router.get("/notifications/unread-count")
def get_unread_count(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    unread = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .scalar()
        or 0
    )
    return {"unread_count": int(unread)}


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if notif is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return {"message": "Notification marked as read."}


@router.patch("/notifications/read-all")
def mark_all_notifications_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read.is_(False)).update(
        {"is_read": True}
    )
    db.commit()
    return {"message": "All notifications marked as read."}


@router.get("/announcements")
def list_announcements(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    role = current_user.role.name
    q = db.query(Announcement)
    if role != "super_admin":
        q = q.filter((Announcement.college_id == current_user.college_id) | (Announcement.college_id.is_(None)))
        q = q.filter((Announcement.target_role == "all") | (Announcement.target_role == role))
    rows = q.order_by(Announcement.created_at.desc()).limit(40).all()

    author_ids = {a.author_id for a in rows if a.author_id}
    authors = {u.id: u.full_name for u in db.query(User).filter(User.id.in_(author_ids)).all()} if author_ids else {}

    return {
        "announcements": [
            {
                "id": a.id,
                "college_id": a.college_id,
                "author_name": authors.get(a.author_id, "CampusIQ Administration"),
                "title": a.title,
                "content": a.content,
                "target_role": a.target_role,
                "priority": a.priority,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ]
    }


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def publish_announcement(
    payload: AnnouncementCreateRequest,
    current_user: User = Depends(require_roles("super_admin", "college_admin", "faculty")),
    db: Session = Depends(get_db),
):
    role = current_user.role.name
    if role == "faculty" and payload.target_role not in ("all", "student"):
        raise HTTPException(status_code=403, detail="Faculty can only publish announcements for students.")

    cid = None if role == "super_admin" else current_user.college_id
    target_role = "student" if role == "faculty" else payload.target_role

    ann = Announcement(
        college_id=cid,
        author_id=current_user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        target_role=target_role,
        department_id=payload.department_id,
        priority=payload.priority,
    )
    db.add(ann)
    db.flush()

    # Fan-out in-app notifications to matching active users inside the tenant
    u_q = db.query(User).filter(User.is_active.is_(True), User.id != current_user.id)
    if cid is not None:
        u_q = u_q.filter(User.college_id == cid)
    if target_role != "all":
        r_row = db.query(Role).filter(Role.name == target_role).first()
        if r_row:
            u_q = u_q.filter(User.role_id == r_row.id)

    for recipient in u_q.all():
        create_notification(
            db,
            user_id=recipient.id,
            college_id=recipient.college_id,
            title=f"Announcement: {ann.title}",
            message=ann.content[:180],
            category="announcement",
            link="/announcements",
        )

    log_activity(db, user=current_user, action="publish_announcement", resource_type="announcement", resource_id=ann.id)
    db.commit()
    return {"id": ann.id, "message": "Announcement published and recipients notified."}
