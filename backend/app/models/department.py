"""Department ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


VALID_DEPARTMENTS = (
    "Finance Department",
    "Technical Support Department",
    "Hostel Administration Department",
    "Mental Health Support Department",
)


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
