"""ORM models package exporting all tables and domain constants."""

from app.models.complaint import (
    Complaint,
    ComplaintStatusHistory,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from app.models.counselling_slot import CounsellingSlot, VALID_SLOT_STATUSES
from app.models.department import Department, VALID_DEPARTMENTS
from app.models.user import User, VALID_ROLES

__all__ = [
    "Department",
    "User",
    "Complaint",
    "ComplaintStatusHistory",
    "CounsellingSlot",
    "VALID_DEPARTMENTS",
    "VALID_STATUSES",
    "VALID_PRIORITIES",
    "VALID_SLOT_STATUSES",
    "VALID_ROLES",
]
