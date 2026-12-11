"""SQLAlchemy ORM models for CampusPulse."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


VALID_DEPARTMENTS = (
    "Finance Department",
    "Technical Support Department",
    "Hostel Administration Department",
)

VALID_STATUSES = (
    "Assigned",
    "Under Review",
    "In Progress",
    "Resolved",
)

VALID_ROLES = ("student", "department", "admin")


class Department(Base):
    """Represents one of the supported campus departments."""

    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    staff_members = relationship("User", back_populates="department")
    complaints = relationship("Complaint", back_populates="department")


class User(Base):
    """Unified user table for students, department staff, and admins."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, index=True)
    student_roll_no = Column(String(50), nullable=True)
    department_id = Column(
        Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    department = relationship("Department", back_populates="staff_members")
    complaints = relationship(
        "Complaint",
        back_populates="student",
        foreign_keys="Complaint.student_id",
    )


class Complaint(Base):
    """Campus complaint submitted by a student and routed by AI."""

    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    complaint_code = Column(String(30), unique=True, index=True, nullable=False)
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    original_text = Column(Text, nullable=False)
    clear_description = Column(Text, nullable=False)
    ai_identified_department = Column(String(100), nullable=False)
    status = Column(String(30), nullable=False, default="Assigned", index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    student = relationship(
        "User", back_populates="complaints", foreign_keys=[student_id]
    )
    department = relationship("Department", back_populates="complaints")
    status_history = relationship(
        "ComplaintStatusHistory",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="ComplaintStatusHistory.created_at.asc()",
    )


class ComplaintStatusHistory(Base):
    """Audit trail of every status change or department reassignment."""

    __tablename__ = "complaint_status_history"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(
        Integer,
        ForeignKey("complaints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    old_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=False)
    old_department_name = Column(String(100), nullable=True)
    new_department_name = Column(String(100), nullable=True)
    note = Column(Text, nullable=True)
    updated_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_by_name = Column(String(120), nullable=False)
    updated_by_role = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="status_history")
