"""User ORM model for students, department staff, and admins."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.database import Base
from app.models.department import utcnow

VALID_ROLES = ("student", "department", "admin")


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
