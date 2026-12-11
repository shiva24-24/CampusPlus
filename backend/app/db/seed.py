"""Database initialization and seeding for departments, staff, and admin."""

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Department, User

DEFAULT_DEPARTMENTS = [
    {
        "name": "Finance Department",
        "code": "FIN",
        "description": "Handles tuition fees, scholarships, fee receipts, refunds, fines, and billing inquiries.",
    },
    {
        "name": "Technical Support Department",
        "code": "TECH",
        "description": "Handles campus Wi-Fi, internet connectivity, lab systems, projectors, LMS, and IT infrastructure.",
    },
    {
        "name": "Hostel Administration Department",
        "code": "HOSTEL",
        "description": "Handles hostel room maintenance, mess/dining, water/electricity, plumbing, and residential facilities.",
    },
]

DEFAULT_STAFF_AND_ADMIN = [
    {
        "full_name": "CampusPulse Administrator",
        "email": "admin@campuspulse.edu",
        "password": "Admin@CampusPulse2026",
        "role": "admin",
        "department_name": None,
    },
    {
        "full_name": "Finance Department Staff",
        "email": "finance@campuspulse.edu",
        "password": "Finance@Dept2026",
        "role": "department",
        "department_name": "Finance Department",
    },
    {
        "full_name": "Technical Support Staff",
        "email": "techsupport@campuspulse.edu",
        "password": "TechSupport@Dept2026",
        "role": "department",
        "department_name": "Technical Support Department",
    },
    {
        "full_name": "Hostel Administration Staff",
        "email": "hostel@campuspulse.edu",
        "password": "Hostel@Dept2026",
        "role": "department",
        "department_name": "Hostel Administration Department",
    },
]


def seed_database(db: Session) -> None:
    """Create default departments, department staff accounts, and admin account if absent."""
    dept_map: dict[str, Department] = {}

    for dept_data in DEFAULT_DEPARTMENTS:
        dept = (
            db.query(Department)
            .filter(
                or_(
                    Department.name == dept_data["name"],
                    Department.code == dept_data["code"],
                )
            )
            .first()
        )
        if dept is None:
            dept = Department(**dept_data)
            db.add(dept)
            db.flush()
        dept_map[dept.name] = dept

    for account in DEFAULT_STAFF_AND_ADMIN:
        existing_user = db.query(User).filter(User.email == account["email"]).first()
        if existing_user is None:
            dept_id = (
                dept_map[account["department_name"]].id
                if account["department_name"]
                else None
            )
            user = User(
                full_name=account["full_name"],
                email=account["email"],
                password_hash=hash_password(account["password"]),
                role=account["role"],
                department_id=dept_id,
            )
            db.add(user)

    db.commit()
