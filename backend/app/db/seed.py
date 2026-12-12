"""Database initialization and seeding for departments, staff, and admin."""

from datetime import datetime, timedelta, timezone
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import CounsellingSlot, Department, User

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
    {
        "name": "Mental Health Support Department",
        "code": "MENTAL",
        "description": "Provides student counselling, stress and anxiety support, academic pressure guidance, emotional wellbeing, and appointment scheduling.",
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
    {
        "full_name": "Mental Health Counselling Staff",
        "email": "mentalhealth@campuspulse.edu",
        "password": "MentalHealth@Dept2026",
        "role": "department",
        "department_name": "Mental Health Support Department",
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

    db.flush()

    mental_dept = dept_map.get("Mental Health Support Department")
    if mental_dept is not None:
        has_slots = (
            db.query(CounsellingSlot.id)
            .filter(CounsellingSlot.department_id == mental_dept.id)
            .first()
        )
        if has_slots is None:
            staff_user = (
                db.query(User)
                .filter(User.email == "mentalhealth@campuspulse.edu")
                .first()
            )
            base_date = datetime.now(timezone.utc).date()
            default_slots = [
                {
                    "counsellor_name": "Dr. Ananya Sharma",
                    "slot_date": (base_date + timedelta(days=1)).isoformat(),
                    "start_time": "10:00 AM",
                    "end_time": "10:45 AM",
                    "session_mode": "In-Person",
                },
                {
                    "counsellor_name": "Dr. Ananya Sharma",
                    "slot_date": (base_date + timedelta(days=1)).isoformat(),
                    "start_time": "02:30 PM",
                    "end_time": "03:15 PM",
                    "session_mode": "Online Video",
                },
                {
                    "counsellor_name": "Dr. Vikram Nair",
                    "slot_date": (base_date + timedelta(days=2)).isoformat(),
                    "start_time": "11:00 AM",
                    "end_time": "11:45 AM",
                    "session_mode": "In-Person",
                },
                {
                    "counsellor_name": "Ms. Meera Iyer",
                    "slot_date": (base_date + timedelta(days=2)).isoformat(),
                    "start_time": "04:00 PM",
                    "end_time": "04:45 PM",
                    "session_mode": "Online Video",
                },
                {
                    "counsellor_name": "Dr. Vikram Nair",
                    "slot_date": (base_date + timedelta(days=3)).isoformat(),
                    "start_time": "09:30 AM",
                    "end_time": "10:15 AM",
                    "session_mode": "In-Person",
                },
            ]
            for slot_item in default_slots:
                db.add(
                    CounsellingSlot(
                        department_id=mental_dept.id,
                        counsellor_name=slot_item["counsellor_name"],
                        slot_date=slot_item["slot_date"],
                        start_time=slot_item["start_time"],
                        end_time=slot_item["end_time"],
                        session_mode=slot_item["session_mode"],
                        status="Available",
                        created_by_id=staff_user.id if staff_user else None,
                    )
                )

    db.commit()
