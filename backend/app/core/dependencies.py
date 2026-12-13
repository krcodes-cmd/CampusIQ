from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Iterable, Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import decode_token
from app.models.system import ActivityLog, AuditLog
from app.models.tenant import College
from app.models.user import Faculty, FacultyStudentAssignment, Student, User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    token = credentials.credentials
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired.")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")

    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    jti = payload.get("jti")
    sub = payload.get("sub")
    if not jti or not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token payload.")

    session = db.query(UserSession).filter(UserSession.jti == jti).first()
    if session is None or session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session is invalid or logged out.")

    now = datetime.now(timezone.utc)
    if session.expires_at and session.expires_at < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has expired.")

    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.college),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.placement_profile),
        )
        .filter(User.id == int(sub))
        .first()
    )
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or missing.")

    if user.role.name != "super_admin":
        if user.college_id is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant association missing.")
        college = user.college or db.query(College).filter(College.id == user.college_id).first()
        if college is None or not college.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="College account is inactive.")

    return user


def require_roles(*allowed_roles: str) -> Callable:
    allowed = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied for role '{current_user.role.name}'.",
            )
        return current_user

    return _checker


def assert_college_access(user: User, target_college_id: Optional[int]) -> None:
    """Strictly enforces multi-tenant isolation at the API & DB boundary."""
    if user.role.name == "super_admin":
        return
    if target_college_id is None or user.college_id != target_college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-college data access is forbidden.",
        )


def assert_student_record_access(db: Session, user: User, student: Student) -> None:
    """Checks tenant isolation + fine-grained role permissions for a specific student."""
    assert_college_access(user, student.college_id)
    role_name = user.role.name
    if role_name in ("super_admin", "college_admin", "placement_officer"):
        return
    if role_name == "student":
        if student.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Students can only access their own records.")
        return
    if role_name == "faculty":
        faculty = user.faculty_profile or db.query(Faculty).filter(Faculty.user_id == user.id).first()
        if faculty is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faculty profile not found.")
        assigned = (
            db.query(FacultyStudentAssignment)
            .filter(
                FacultyStudentAssignment.faculty_id == faculty.id,
                FacultyStudentAssignment.student_id == student.id,
                FacultyStudentAssignment.college_id == user.college_id,
            )
            .first()
        )
        if assigned is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Faculty can only access assigned student records.",
            )
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized role.")


def log_activity(
    db: Session,
    user: Optional[User],
    action: str,
    resource_type: str,
    resource_id: Optional[str | int] = None,
    details: Optional[dict] = None,
    request: Optional[Request] = None,
    college_id: Optional[int] = None,
) -> None:
    entry = ActivityLog(
        college_id=college_id if college_id is not None else (user.college_id if user else None),
        user_id=user.id if user else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        details=details or {},
        ip_address=request.client.host if request and request.client else None,
    )
    db.add(entry)


def log_audit(
    db: Session,
    actor: Optional[User],
    event_type: str,
    description: str,
    severity: str = "info",
    college_id: Optional[int] = None,
    metadata: Optional[dict] = None,
) -> None:
    entry = AuditLog(
        college_id=college_id if college_id is not None else (actor.college_id if actor else None),
        actor_id=actor.id if actor else None,
        event_type=event_type,
        severity=severity,
        description=description,
        metadata_json=metadata or {},
    )
    db.add(entry)
