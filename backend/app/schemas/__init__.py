"""Pydantic schemas package."""

from app.schemas.admin import AdminStatsOut, DepartmentStatOut
from app.schemas.auth import (
    LoginRequest,
    StudentRegisterRequest,
    TokenResponse,
    UserOut,
)
from app.schemas.complaint import (
    ComplaintCreateRequest,
    ComplaintOut,
    ComplaintStatus,
    DepartmentName,
    ReassignDepartmentRequest,
    StatusHistoryOut,
    StatusUpdateRequest,
    StudentSummaryOut,
)
from app.schemas.department import DepartmentOut

__all__ = [
    "StudentRegisterRequest",
    "LoginRequest",
    "UserOut",
    "TokenResponse",
    "DepartmentOut",
    "DepartmentName",
    "ComplaintStatus",
    "ComplaintCreateRequest",
    "StatusUpdateRequest",
    "ReassignDepartmentRequest",
    "StatusHistoryOut",
    "StudentSummaryOut",
    "ComplaintOut",
    "DepartmentStatOut",
    "AdminStatsOut",
]
