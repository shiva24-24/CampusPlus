"""Complaint and ComplaintStatusHistory ORM models."""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base
from app.models.department import utcnow

VALID_STATUSES = (
    "Assigned",
    "Under Review",
    "In Progress",
    "Resolved",
)

VALID_PRIORITIES = ("Normal", "High", "Urgent")


class Complaint(Base):
    """Campus complaint or support request submitted by a student and routed by AI."""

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
    problem_category = Column(String(100), nullable=False, default="General Support")
    priority = Column(String(20), nullable=False, default="Normal")
    assigned_counsellor = Column(String(120), nullable=True)
    followup_requested = Column(Boolean, nullable=False, default=False)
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
    counselling_slots = relationship(
        "CounsellingSlot",
        back_populates="complaint",
        order_by="CounsellingSlot.slot_date.asc(), CounsellingSlot.start_time.asc()",
    )


class ComplaintStatusHistory(Base):
    """Audit trail of every status change, counsellor assignment, or reassignment."""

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
