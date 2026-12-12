"""Counselling appointment slot ORM model for Mental Health Support."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base
from app.models.department import utcnow

VALID_SLOT_STATUSES = ("Available", "Booked", "Completed", "Cancelled")


class CounsellingSlot(Base):
    """Represents a counselling session time slot offered by Mental Health staff."""

    __tablename__ = "counselling_slots"

    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(
        Integer,
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    counsellor_name = Column(String(120), nullable=False)
    slot_date = Column(String(20), nullable=False, index=True)
    start_time = Column(String(20), nullable=False)
    end_time = Column(String(20), nullable=False)
    session_mode = Column(
        String(80), nullable=False, default="In-Person (Wellness Room 201)"
    )
    status = Column(String(30), nullable=False, default="Available", index=True)
    complaint_id = Column(
        Integer,
        ForeignKey("complaints.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    student_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    session_notes = Column(Text, nullable=True)
    created_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    complaint = relationship("Complaint", back_populates="counselling_slots")
    student = relationship("User", foreign_keys=[student_id])
