"""Complaint request and response schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

DepartmentName = Literal[
    "Finance Department",
    "Technical Support Department",
    "Hostel Administration Department",
]

ComplaintStatus = Literal[
    "Assigned",
    "Under Review",
    "In Progress",
    "Resolved",
]


class ComplaintCreateRequest(BaseModel):
    complaint_text: str = Field(..., min_length=10, max_length=4000)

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
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None


class ReassignDepartmentRequest(BaseModel):
    department_id: int
    note: Optional[str] = Field(None, max_length=1000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None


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
    department_id: int
    department_name: str
    student: StudentSummaryOut
    created_at: datetime
    updated_at: datetime
    status_history: list[StatusHistoryOut] = []
