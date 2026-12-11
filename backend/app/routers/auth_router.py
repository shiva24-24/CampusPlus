"""Authentication and shared reference routes."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.database import get_db
from app.models import Department, User
from app.schemas import (
    DepartmentOut,
    LoginRequest,
    StudentRegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services.complaint_service import build_user_out

router = APIRouter(prefix="/api", tags=["Authentication & Reference"])


def _authenticate_user(db: Session, email: str, password: str) -> User:
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return user


@router.post(
    "/auth/student/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register_student(
    payload: StudentRegisterRequest,
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    student = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="student",
        student_roll_no=(
            payload.student_roll_no.strip() if payload.student_roll_no else None
        ),
    )
    db.add(student)
    db.commit()
    db.refresh(student)

    token = create_access_token(user_id=student.id, role=student.role)
    return TokenResponse(access_token=token, user=build_user_out(student))


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    summary="Log in to Student, Department, or Admin portal",
)
def login(
    payload: LoginRequest,
    portal: Optional[str] = Query(
        None,
        description="Optional portal role check: student, department, or admin",
    ),
    db: Session = Depends(get_db),
):
    user = _authenticate_user(db, payload.email, payload.password)
    if portal and user.role != portal:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This account belongs to the '{user.role}' portal, not '{portal}'.",
        )

    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=build_user_out(user))


@router.post(
    "/auth/token",
    response_model=TokenResponse,
    summary="OAuth2 password flow token endpoint (for Swagger UI Authorize)",
)
def login_oauth_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = _authenticate_user(db, form_data.username, form_data.password)
    token = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(access_token=token, user=build_user_out(user))


@router.get(
    "/auth/me",
    response_model=UserOut,
    summary="Get the currently authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_user)):
    return build_user_out(current_user)


@router.get(
    "/departments",
    response_model=list[DepartmentOut],
    summary="List all supported CampusPulse departments",
)
def list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.id.asc()).all()
