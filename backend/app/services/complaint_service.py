"""Shared complaint domain logic, queries, serialization, and analytics."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Complaint,
    ComplaintStatusHistory,
    CounsellingSlot,
    Department,
    User,
    VALID_STATUSES,
)
from app.schemas import (
    AdminStatsOut,
    ComplaintOut,
    CounsellingSlotOut,
    DepartmentStatOut,
    StatusHistoryOut,
    StudentSummaryOut,
    UserOut,
)
from app.services.ai_service import analyze_complaint, infer_problem_category


def build_user_out(user: User) -> UserOut:
    """Serialize a User ORM object into UserOut."""
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        student_roll_no=user.student_roll_no,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        created_at=user.created_at,
    )


def serialize_counselling_slot(
    slot: CounsellingSlot, *, complaint_code: Optional[str] = None
) -> CounsellingSlotOut:
    """Serialize a CounsellingSlot ORM instance."""
    resolved_code = complaint_code or (
        slot.complaint.complaint_code if slot.complaint else None
    )
    return CounsellingSlotOut(
        id=slot.id,
        department_id=slot.department_id,
        counsellor_name=slot.counsellor_name,
        slot_date=slot.slot_date,
        start_time=slot.start_time,
        end_time=slot.end_time,
        session_mode=slot.session_mode,
        status=slot.status,
        complaint_id=slot.complaint_id,
        complaint_code=resolved_code,
        student_id=slot.student_id,
        student_name=slot.student.full_name if slot.student else None,
        session_notes=slot.session_notes,
        created_at=slot.created_at,
        updated_at=slot.updated_at,
    )


def serialize_complaint(complaint: Complaint) -> ComplaintOut:
    """Serialize a Complaint ORM instance with student, history, and counselling slots."""
    return ComplaintOut(
        id=complaint.id,
        complaint_code=complaint.complaint_code,
        status=complaint.status,
        original_text=complaint.original_text,
        clear_description=complaint.clear_description,
        ai_identified_department=complaint.ai_identified_department,
        problem_category=complaint.problem_category,
        priority=complaint.priority,
        assigned_counsellor=complaint.assigned_counsellor,
        followup_requested=complaint.followup_requested,
        department_id=complaint.department_id,
        department_name=complaint.department.name,
        student=StudentSummaryOut(
            id=complaint.student.id,
            full_name=complaint.student.full_name,
            email=complaint.student.email,
            student_roll_no=complaint.student.student_roll_no,
        ),
        created_at=complaint.created_at,
        updated_at=complaint.updated_at,
        status_history=[
            StatusHistoryOut(
                id=item.id,
                old_status=item.old_status,
                new_status=item.new_status,
                old_department_name=item.old_department_name,
                new_department_name=item.new_department_name,
                note=item.note,
                updated_by_name=item.updated_by_name,
                updated_by_role=item.updated_by_role,
                created_at=item.created_at,
            )
            for item in complaint.status_history
        ],
        counselling_slots=[
            serialize_counselling_slot(s, complaint_code=complaint.complaint_code)
            for s in complaint.counselling_slots
        ],
    )


def base_complaint_query(db: Session):
    """Eager-loaded Complaint query shared across all portals."""
    return db.query(Complaint).options(
        joinedload(Complaint.student),
        joinedload(Complaint.department),
        joinedload(Complaint.status_history),
        joinedload(Complaint.counselling_slots).joinedload(CounsellingSlot.student),
    )


def get_complaint_or_404(db: Session, complaint_code: str) -> Complaint:
    complaint = (
        base_complaint_query(db)
        .filter(Complaint.complaint_code == complaint_code)
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )
    return complaint


def apply_complaint_filters(
    query,
    *,
    department_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
):
    """Apply uniform department, status, and keyword filters."""
    if department_id is not None:
        query = query.filter(Complaint.department_id == department_id)

    if status_filter:
        if status_filter not in VALID_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status filter. Must be one of: {', '.join(VALID_STATUSES)}",
            )
        query = query.filter(Complaint.status == status_filter)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.join(Complaint.student).filter(
            or_(
                Complaint.complaint_code.ilike(term),
                Complaint.original_text.ilike(term),
                Complaint.clear_description.ilike(term),
                Complaint.problem_category.ilike(term),
                User.full_name.ilike(term),
                User.email.ilike(term),
                User.student_roll_no.ilike(term),
            )
        )

    return query


def create_student_complaint(
    db: Session,
    student: User,
    complaint_text: str,
    preferred_department: Optional[str] = None,
) -> ComplaintOut:
    """Analyze complaint with local models, assign department, and persist."""
    ai_result = analyze_complaint(complaint_text)
    target_department_name = preferred_department or ai_result.department
    problem_category = (
        infer_problem_category(complaint_text, target_department_name)
        if preferred_department and preferred_department != ai_result.department
        else ai_result.problem_category
    )

    department = (
        db.query(Department)
        .filter(Department.name == target_department_name)
        .first()
    )
    if department is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Target department is not initialized in the database.",
        )

    year = datetime.now(timezone.utc).year
    complaint = Complaint(
        complaint_code="TEMP",
        student_id=student.id,
        department_id=department.id,
        original_text=complaint_text,
        clear_description=ai_result.clear_problem_description,
        ai_identified_department=ai_result.department,
        problem_category=problem_category,
        priority=ai_result.priority,
        status="Assigned",
    )
    db.add(complaint)
    db.flush()

    complaint.complaint_code = f"CP-{year}-{complaint.id:04d}"

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=None,
            new_status="Assigned",
            old_department_name=None,
            new_department_name=department.name,
            note=f"Request submitted ({problem_category}, Priority: {ai_result.priority}) and assigned to {department.name}.",
            updated_by_id=student.id,
            updated_by_name=student.full_name,
            updated_by_role="student",
        )
    )
    db.commit()

    saved = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(saved)


def update_complaint_status(
    db: Session,
    complaint: Complaint,
    actor: User,
    new_status: str,
    note: Optional[str],
) -> ComplaintOut:
    """Update complaint status and append an audit trail entry."""
    old_status = complaint.status
    if old_status == new_status and not note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a new status or a progress note to record an update.",
        )

    complaint.status = new_status
    complaint.updated_at = datetime.now(timezone.utc)

    actor_label = " by Admin" if actor.role == "admin" else ""
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            note=note or f"Status updated{actor_label} from {old_status} to {new_status}.",
            updated_by_id=actor.id,
            updated_by_name=actor.full_name,
            updated_by_role=actor.role,
        )
    )
    db.commit()

    refreshed = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(refreshed)


def reassign_complaint_department(
    db: Session,
    complaint: Complaint,
    admin_user: User,
    target_department_id: int,
    note: Optional[str],
) -> ComplaintOut:
    """Reassign a complaint to another department and record in history."""
    target_dept = (
        db.query(Department)
        .filter(Department.id == target_department_id)
        .first()
    )
    if target_dept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target department not found.",
        )

    if complaint.department_id == target_dept.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Complaint is already assigned to {target_dept.name}.",
        )

    old_dept_name = complaint.department.name
    complaint.department_id = target_dept.id
    complaint.updated_at = datetime.now(timezone.utc)

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=complaint.status,
            new_status=complaint.status,
            old_department_name=old_dept_name,
            new_department_name=target_dept.name,
            note=note or f"Reassigned by Admin from {old_dept_name} to {target_dept.name}.",
            updated_by_id=admin_user.id,
            updated_by_name=admin_user.full_name,
            updated_by_role="admin",
        )
    )
    db.commit()

    refreshed = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(refreshed)


def compute_admin_stats(db: Session) -> AdminStatsOut:
    """Compute system-wide and per-department complaint statistics."""
    departments = db.query(Department).order_by(Department.id.asc()).all()
    total_students = (
        db.query(func.count(User.id)).filter(User.role == "student").scalar() or 0
    )

    rows = (
        db.query(
            Complaint.department_id,
            Complaint.status,
            func.count(Complaint.id),
        )
        .group_by(Complaint.department_id, Complaint.status)
        .all()
    )

    counts_by_dept: dict[int, dict[str, int]] = {
        dept.id: {s: 0 for s in VALID_STATUSES} for dept in departments
    }
    for dept_id, comp_status, cnt in rows:
        if dept_id in counts_by_dept and comp_status in counts_by_dept[dept_id]:
            counts_by_dept[dept_id][comp_status] = int(cnt)

    dept_stats: list[DepartmentStatOut] = []
    totals = {s: 0 for s in VALID_STATUSES}

    for dept in departments:
        d_counts = counts_by_dept[dept.id]
        dept_total = sum(d_counts.values())
        for s in VALID_STATUSES:
            totals[s] += d_counts[s]
        dept_stats.append(
            DepartmentStatOut(
                department_id=dept.id,
                department_name=dept.name,
                department_code=dept.code,
                total=dept_total,
                assigned=d_counts["Assigned"],
                under_review=d_counts["Under Review"],
                in_progress=d_counts["In Progress"],
                resolved=d_counts["Resolved"],
            )
        )

    return AdminStatsOut(
        total_complaints=sum(totals.values()),
        assigned=totals["Assigned"],
        under_review=totals["Under Review"],
        in_progress=totals["In Progress"],
        resolved=totals["Resolved"],
        total_students=int(total_students),
        departments=dept_stats,
    )


MENTAL_HEALTH_DEPARTMENT = "Mental Health Support Department"


def _require_mental_health_department(department: Department) -> None:
    if department.name != MENTAL_HEALTH_DEPARTMENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Counselling scheduling is only managed by the Mental Health Support Department.",
        )


def list_available_counselling_slots(db: Session) -> list[CounsellingSlotOut]:
    """List open appointment slots available for students to book."""
    dept = (
        db.query(Department)
        .filter(Department.name == MENTAL_HEALTH_DEPARTMENT)
        .first()
    )
    if dept is None:
        return []
    slots = (
        db.query(CounsellingSlot)
        .filter(
            CounsellingSlot.department_id == dept.id,
            CounsellingSlot.status == "Available",
        )
        .order_by(CounsellingSlot.slot_date.asc(), CounsellingSlot.start_time.asc())
        .all()
    )
    return [serialize_counselling_slot(s) for s in slots]


def list_department_counselling_slots(
    db: Session, staff_user: User
) -> list[CounsellingSlotOut]:
    """List all counselling slots belonging to the Mental Health department."""
    _require_mental_health_department(staff_user.department)
    slots = (
        db.query(CounsellingSlot)
        .options(
            joinedload(CounsellingSlot.complaint),
            joinedload(CounsellingSlot.student),
        )
        .filter(CounsellingSlot.department_id == staff_user.department_id)
        .order_by(CounsellingSlot.slot_date.asc(), CounsellingSlot.start_time.asc())
        .all()
    )
    return [serialize_counselling_slot(s) for s in slots]


def create_counselling_slot(
    db: Session,
    staff_user: User,
    *,
    counsellor_name: str,
    slot_date: str,
    start_time: str,
    end_time: str,
    session_mode: str,
) -> CounsellingSlotOut:
    """Publish a new available counselling slot for student booking."""
    _require_mental_health_department(staff_user.department)
    slot = CounsellingSlot(
        department_id=staff_user.department_id,
        counsellor_name=counsellor_name,
        slot_date=slot_date,
        start_time=start_time,
        end_time=end_time,
        session_mode=session_mode,
        status="Available",
        created_by_id=staff_user.id,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return serialize_counselling_slot(slot)


def delete_counselling_slot(db: Session, staff_user: User, slot_id: int) -> None:
    """Remove an unbooked counselling slot."""
    _require_mental_health_department(staff_user.department)
    slot = (
        db.query(CounsellingSlot)
        .filter(
            CounsellingSlot.id == slot_id,
            CounsellingSlot.department_id == staff_user.department_id,
        )
        .first()
    )
    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Counselling slot not found.",
        )
    if slot.status in ("Booked", "Completed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete a slot that is already {slot.status.lower()}.",
        )
    db.delete(slot)
    db.commit()


def assign_counsellor_to_complaint(
    db: Session,
    complaint: Complaint,
    staff_user: User,
    counsellor_name: str,
    note: Optional[str],
) -> ComplaintOut:
    """Assign a counsellor to a Mental Health support request."""
    _require_mental_health_department(complaint.department)
    old_status = complaint.status
    new_status = "Under Review" if old_status == "Assigned" else old_status

    complaint.assigned_counsellor = counsellor_name
    complaint.status = new_status
    complaint.updated_at = datetime.now(timezone.utc)

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            note=note or f"Assigned to counsellor {counsellor_name}.",
            updated_by_id=staff_user.id,
            updated_by_name=staff_user.full_name,
            updated_by_role=staff_user.role,
        )
    )
    db.commit()
    refreshed = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(refreshed)


def book_counselling_slot(
    db: Session, student: User, complaint_code: str, slot_id: int
) -> ComplaintOut:
    """Book an available counselling slot for a student's Mental Health request."""
    complaint = (
        base_complaint_query(db)
        .filter(
            Complaint.complaint_code == complaint_code,
            Complaint.student_id == student.id,
        )
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Support request not found.",
        )
    if complaint.department.name != MENTAL_HEALTH_DEPARTMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Appointment scheduling is only available for Mental Health Support requests.",
        )

    active_booked = any(s.status == "Booked" for s in complaint.counselling_slots)
    if active_booked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An active appointment is already booked for this request.",
        )

    slot = (
        db.query(CounsellingSlot)
        .filter(
            CounsellingSlot.id == slot_id,
            CounsellingSlot.department_id == complaint.department_id,
        )
        .first()
    )
    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Counselling slot not found.",
        )
    if slot.status != "Available":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Selected counselling slot is no longer available.",
        )

    now = datetime.now(timezone.utc)
    slot.status = "Booked"
    slot.complaint_id = complaint.id
    slot.student_id = student.id
    slot.updated_at = now

    old_status = complaint.status
    new_status = "In Progress" if old_status in ("Assigned", "Under Review") else old_status
    if not complaint.assigned_counsellor:
        complaint.assigned_counsellor = slot.counsellor_name
    complaint.followup_requested = False
    complaint.status = new_status
    complaint.updated_at = now

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            note=(
                f"Appointment booked with {slot.counsellor_name} on "
                f"{slot.slot_date} ({slot.start_time} - {slot.end_time}, {slot.session_mode})."
            ),
            updated_by_id=student.id,
            updated_by_name=student.full_name,
            updated_by_role="student",
        )
    )
    db.commit()
    refreshed = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(refreshed)


def complete_counselling_session(
    db: Session,
    staff_user: User,
    slot_id: int,
    session_notes: str,
    mark_resolved: bool,
) -> CounsellingSlotOut:
    """Record session completion and counsellor progress notes securely."""
    _require_mental_health_department(staff_user.department)
    slot = (
        db.query(CounsellingSlot)
        .options(
            joinedload(CounsellingSlot.complaint),
            joinedload(CounsellingSlot.student),
        )
        .filter(
            CounsellingSlot.id == slot_id,
            CounsellingSlot.department_id == staff_user.department_id,
        )
        .first()
    )
    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Counselling slot not found.",
        )
    if slot.status != "Booked" or slot.complaint is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only booked counselling sessions can be marked completed.",
        )

    now = datetime.now(timezone.utc)
    slot.status = "Completed"
    slot.session_notes = session_notes
    slot.updated_at = now

    complaint = slot.complaint
    old_status = complaint.status
    new_status = "Resolved" if mark_resolved else "In Progress"
    complaint.status = new_status
    complaint.updated_at = now

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            note=(
                f"Counselling session completed with {slot.counsellor_name}. "
                f"Summary: {session_notes}"
            ),
            updated_by_id=staff_user.id,
            updated_by_name=staff_user.full_name,
            updated_by_role=staff_user.role,
        )
    )
    db.commit()
    db.refresh(slot)
    return serialize_counselling_slot(slot)


def request_followup_session(
    db: Session,
    student: User,
    complaint_code: str,
    note: Optional[str],
) -> ComplaintOut:
    """Allow a student to request a follow-up counselling appointment."""
    complaint = (
        base_complaint_query(db)
        .filter(
            Complaint.complaint_code == complaint_code,
            Complaint.student_id == student.id,
        )
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Support request not found.",
        )
    if complaint.department.name != MENTAL_HEALTH_DEPARTMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Follow-up counselling requests apply to Mental Health Support cases.",
        )

    old_status = complaint.status
    new_status = "In Progress" if old_status == "Resolved" else old_status
    complaint.followup_requested = True
    complaint.status = new_status
    complaint.updated_at = datetime.now(timezone.utc)

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            old_status=old_status,
            new_status=new_status,
            note=note or "Student requested a follow-up counselling appointment.",
            updated_by_id=student.id,
            updated_by_name=student.full_name,
            updated_by_role="student",
        )
    )
    db.commit()
    refreshed = base_complaint_query(db).filter(Complaint.id == complaint.id).first()
    return serialize_complaint(refreshed)
