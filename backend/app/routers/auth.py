from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.dependencies import bearer_scheme, get_current_user, log_activity, log_audit
from app.core.security import (
    create_token,
    decode_token,
    generate_reset_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.tenant import College
from app.models.user import PasswordResetToken, User, UserSession
from app.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    ResetPasswordRequest,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user: User) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role.name,
        "college_id": user.college_id,
        "college_name": user.college.name if user.college else None,
        "college_code": user.college.code if user.college else None,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }
    if user.student_profile:
        st = user.student_profile
        data["student_profile"] = {
            "id": st.id,
            "enrollment_number": st.enrollment_number,
            "department_id": st.department_id,
            "department_name": st.department.name if st.department else None,
            "course_id": st.course_id,
            "course_name": st.course.name if st.course else None,
            "current_semester": st.current_semester,
            "cgpa": st.cgpa,
            "attendance_percentage": st.attendance_percentage,
            "previous_backlogs": st.previous_backlogs,
            "study_hours_per_week": st.study_hours_per_week,
            "skills": st.skills,
            "interests": st.interests,
            "bio": st.bio,
            "linkedin_url": st.linkedin_url,
            "github_url": st.github_url,
            "placement_status": st.placement_status,
        }
    if user.faculty_profile:
        fc = user.faculty_profile
        data["faculty_profile"] = {
            "id": fc.id,
            "employee_id": fc.employee_id,
            "department_id": fc.department_id,
            "department_name": fc.department.name if fc.department else None,
            "designation": fc.designation,
            "specialization": fc.specialization,
        }
    if user.placement_profile:
        po = user.placement_profile
        data["placement_profile"] = {
            "id": po.id,
            "employee_id": po.employee_id,
            "designation": po.designation,
            "office_contact": po.office_contact,
        }
    return data


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.college),
            joinedload(User.student_profile),
            joinedload(User.faculty_profile),
            joinedload(User.placement_profile),
        )
        .filter(User.email == payload.email.strip().lower())
        .first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been deactivated.")

    if user.role.name != "super_admin":
        college = user.college or db.query(College).filter(College.id == user.college_id).first()
        if college is None or not college.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your institution is currently inactive.")

    access_token, access_jti, access_exp = create_token(
        subject=str(user.id),
        role=user.role.name,
        college_id=user.college_id,
        token_type="access",
    )
    refresh_token, _refresh_jti, _refresh_exp = create_token(
        subject=str(user.id),
        role=user.role.name,
        college_id=user.college_id,
        token_type="refresh",
    )

    session = UserSession(user_id=user.id, jti=access_jti, expires_at=access_exp)
    db.add(session)
    user.last_login_at = datetime.now(timezone.utc)
    log_activity(db, user=user, action="user_login", resource_type="auth", resource_id=user.id, request=request)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        payload = decode_token(credentials.credentials)
        jti = payload.get("jti")
        if jti:
            session = db.query(UserSession).filter(UserSession.jti == jti).first()
            if session and session.revoked_at is None:
                session.revoked_at = datetime.now(timezone.utc)
    log_activity(db, user=current_user, action="user_logout", resource_type="auth", resource_id=current_user.id)
    db.commit()
    return {"message": "Logged out successfully."}


@router.post("/refresh")
def refresh_access_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

    if claims.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token type.")

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.college))
        .filter(User.id == int(claims["sub"]))
        .first()
    )
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or missing.")

    access_token, access_jti, access_exp = create_token(
        subject=str(user.id),
        role=user.role.name,
        college_id=user.college_id,
        token_type="access",
    )
    db.add(UserSession(user_id=user.id, jti=access_jti, expires_at=access_exp))
    db.commit()
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"user": _serialize_user(current_user)}


@router.put("/profile")
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()

    if current_user.student_profile:
        st = current_user.student_profile
        if payload.bio is not None:
            st.bio = payload.bio.strip()
        if payload.linkedin_url is not None:
            st.linkedin_url = payload.linkedin_url.strip()
        if payload.github_url is not None:
            st.github_url = payload.github_url.strip()
        if payload.study_hours_per_week is not None:
            st.study_hours_per_week = payload.study_hours_per_week
        if payload.interests is not None:
            st.interests = [i.strip() for i in payload.interests if i.strip()]

    log_activity(db, user=current_user, action="update_profile", resource_type="user", resource_id=current_user.id)
    db.commit()
    db.refresh(current_user)
    return {"user": _serialize_user(current_user), "message": "Profile updated successfully."}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

    current_user.password_hash = hash_password(payload.new_password)
    log_audit(
        db,
        actor=current_user,
        event_type="password_changed",
        description=f"User {current_user.email} changed their password.",
    )
    db.commit()
    return {"message": "Password changed successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if user is None:
        # Safe generic response, no account enumeration leak in production; local token only if found
        return {
            "message": "If an account with that email exists, a password reset token has been generated.",
            "reset_token": None,
        }

    raw_token = generate_reset_token()
    token_row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.add(token_row)
    log_audit(
        db,
        actor=user,
        event_type="password_reset_requested",
        description=f"Password reset token generated for {user.email}.",
    )
    db.commit()
    return {
        "message": "Password reset token generated (local development mode — email delivery is disabled per spec).",
        "reset_token": raw_token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    t_hash = hash_token(payload.token.strip())
    token_row = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == t_hash, PasswordResetToken.used_at.is_(None))
        .first()
    )
    now = datetime.now(timezone.utc)
    if token_row is None or token_row.expires_at < now:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")

    user = db.query(User).filter(User.id == token_row.user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="Associated user not found.")

    user.password_hash = hash_password(payload.new_password)
    token_row.used_at = now
    log_audit(
        db,
        actor=user,
        event_type="password_reset_completed",
        description=f"Password reset completed for {user.email}.",
    )
    db.commit()
    return {"message": "Password has been reset successfully. You may now log in."}
