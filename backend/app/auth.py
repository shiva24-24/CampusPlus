"""Authentication, password hashing, JWT tokens, and RBAC dependencies."""

from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Complaint, User
from app.schemas import ComplaintOut, StatusHistoryOut, StudentSummaryOut, UserOut

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except ValueError:
        return False


def create_access_token(
    user_id: int, role: str, expires_delta: Optional[timedelta] = None
) -> str:
    """Create a signed JWT access token."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Decode JWT token and return the authenticated User ORM object."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        sub = payload.get("sub")
        if sub is None:
            raise credentials_exception
        user_id = int(sub)
    except (JWTError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user


def require_student(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student portal access required.",
        )
    return current_user


def require_department(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "department" or current_user.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Department staff portal access required.",
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin portal access required.",
        )
    return current_user


def build_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        student_roll_no=user.student_roll_no,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        created_at=user.created_at,
    )


def serialize_complaint(complaint: Complaint) -> ComplaintOut:
    """Convert a Complaint ORM instance into the API response schema."""
    return ComplaintOut(
        id=complaint.id,
        complaint_code=complaint.complaint_code,
        status=complaint.status,
        original_text=complaint.original_text,
        clear_description=complaint.clear_description,
        ai_identified_department=complaint.ai_identified_department,
        department_id=complaint.department_id,
        department_name=complaint.department.name,
        student=StudentSummaryOut(
            id=complaint.student.id,
            full_name=complaint.student.full_name,
            email=complaint.student.email,
            student_roll_no=complaint.student.student_roll_no,
        ),
        created_at=complaint.created_at,
        updated_at=complaint.updated_at,
        status_history=[
            StatusHistoryOut(
                id=item.id,
                old_status=item.old_status,
                new_status=item.new_status,
                old_department_name=item.old_department_name,
                new_department_name=item.new_department_name,
                note=item.note,
                updated_by_name=item.updated_by_name,
                updated_by_role=item.updated_by_role,
                created_at=item.created_at,
            )
            for item in complaint.status_history
        ],
    )
