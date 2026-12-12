"""Complaint request and response schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

DepartmentName = Literal[
    "Finance Department",
    "Technical Support Department",
    "Hostel Administration Department",
    "Mental Health Support Department",
]

ComplaintStatus = Literal[
    "Assigned",
    "Under Review",
    "In Progress",
    "Resolved",
]

ComplaintPriority = Literal["Normal", "High", "Urgent"]

SlotStatus = Literal["Available", "Booked", "Completed", "Cancelled"]

SessionMode = Literal["In-Person", "Online Video"]


def _clean_optional_text(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    cleaned = v.strip()
    return cleaned or None


class ComplaintCreateRequest(BaseModel):
    complaint_text: str = Field(..., min_length=10, max_length=4000)
    preferred_department: Optional[DepartmentName] = None

    @field_validator("complaint_text")
    @classmethod
    def clean_text(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 10:
            raise ValueError("Complaint description must be at least 10 characters.")
        return cleaned


class StatusUpdateRequest(BaseModel):
    status: ComplaintStatus
    note: Optional[str] = Field(None, max_length=1000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: Optional[str]) -> Optional[str]:
        return _clean_optional_text(v)


class ReassignDepartmentRequest(BaseModel):
    department_id: int
    note: Optional[str] = Field(None, max_length=1000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: Optional[str]) -> Optional[str]:
        return _clean_optional_text(v)


class AssignCounsellorRequest(BaseModel):
    counsellor_name: str = Field(..., min_length=2, max_length=120)
    note: Optional[str] = Field(None, max_length=1000)

    @field_validator("counsellor_name")
    @classmethod
    def clean_counsellor(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Counsellor name must be at least 2 characters.")
        return cleaned

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: Optional[str]) -> Optional[str]:
        return _clean_optional_text(v)


class CounsellingSlotCreateRequest(BaseModel):
    counsellor_name: str = Field(..., min_length=2, max_length=120)
    slot_date: str = Field(..., min_length=8, max_length=20)
    start_time: str = Field(..., min_length=4, max_length=20)
    end_time: str = Field(..., min_length=4, max_length=20)
    session_mode: SessionMode = "In-Person"

    @field_validator("counsellor_name", "slot_date", "start_time", "end_time")
    @classmethod
    def strip_required(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class BookSlotRequest(BaseModel):
    slot_id: int


class CompleteSessionRequest(BaseModel):
    session_notes: str = Field(..., min_length=5, max_length=2000)
    mark_resolved: bool = True

    @field_validator("session_notes")
    @classmethod
    def clean_session_notes(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 5:
            raise ValueError("Session notes must be at least 5 characters.")
        return cleaned


class FollowUpRequest(BaseModel):
    note: Optional[str] = Field(None, max_length=1000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: Optional[str]) -> Optional[str]:
        return _clean_optional_text(v)


class CounsellingSlotOut(BaseModel):
    id: int
    department_id: int
    counsellor_name: str
    slot_date: str
    start_time: str
    end_time: str
    session_mode: str
    status: str
    complaint_id: Optional[int] = None
    complaint_code: Optional[str] = None
    student_id: Optional[int] = None
    student_name: Optional[str] = None
    session_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class StatusHistoryOut(BaseModel):
    id: int
    old_status: Optional[str] = None
    new_status: str
    old_department_name: Optional[str] = None
    new_department_name: Optional[str] = None
    note: Optional[str] = None
    updated_by_name: str
    updated_by_role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StudentSummaryOut(BaseModel):
    id: int
    full_name: str
    email: str
    student_roll_no: Optional[str] = None

    model_config = {"from_attributes": True}


class ComplaintOut(BaseModel):
    id: int
    complaint_code: str
    status: str
    original_text: str
    clear_description: str
    ai_identified_department: str
    problem_category: str = "General Support"
    priority: str = "Normal"
    assigned_counsellor: Optional[str] = None
    followup_requested: bool = False
    department_id: int
    department_name: str
    student: StudentSummaryOut
    created_at: datetime
    updated_at: datetime
    status_history: list[StatusHistoryOut] = []
    counselling_slots: list[CounsellingSlotOut] = []
