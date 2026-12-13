from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.system import Notification


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    category: str = "system",
    college_id: Optional[int] = None,
    link: Optional[str] = None,
) -> Notification:
    notif = Notification(
        college_id=college_id,
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link=link,
        is_read=False,
    )
    db.add(notif)
    return notif
