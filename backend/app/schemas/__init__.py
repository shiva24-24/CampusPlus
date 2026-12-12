"""Pydantic schemas package."""

from app.schemas.admin import AdminStatsOut, DepartmentStatOut
from app.schemas.auth import (
    LoginRequest,
    StudentRegisterRequest,
    TokenResponse,
    UserOut,
)
from app.schemas.complaint import (
    AssignCounsellorRequest,
    BookSlotRequest,
    ComplaintCreateRequest,
    ComplaintOut,
    ComplaintPriority,
    ComplaintStatus,
    CompleteSessionRequest,
    CounsellingSlotCreateRequest,
    CounsellingSlotOut,
    DepartmentName,
    FollowUpRequest,
    ReassignDepartmentRequest,
    SessionMode,
    SlotStatus,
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
    "ComplaintPriority",
    "SlotStatus",
    "SessionMode",
    "ComplaintCreateRequest",
    "StatusUpdateRequest",
    "ReassignDepartmentRequest",
    "AssignCounsellorRequest",
    "CounsellingSlotCreateRequest",
    "CounsellingSlotOut",
    "BookSlotRequest",
    "CompleteSessionRequest",
    "FollowUpRequest",
    "StatusHistoryOut",
    "StudentSummaryOut",
    "ComplaintOut",
    "DepartmentStatOut",
    "AdminStatsOut",
]
