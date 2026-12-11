"""Admin Portal API routes for centralized monitoring and reassignment."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.auth import require_admin, serialize_complaint
from app.database import get_db
from app.models import (
    Complaint,
    ComplaintStatusHistory,
    Department,
    User,
    VALID_STATUSES,
)
from app.schemas import (
    AdminStatsOut,
    ComplaintOut,
    DepartmentStatOut,
    ReassignDepartmentRequest,
    StatusUpdateRequest,
)

router = APIRouter(prefix="/api/admin", tags=["Admin Portal"])


def _complaint_query(db: Session):
    return db.query(Complaint).options(
        joinedload(Complaint.student),
        joinedload(Complaint.department),
        joinedload(Complaint.status_history),
    )


@router.get(
    "/stats",
    response_model=AdminStatsOut,
    summary="Get centralized complaint statistics across all departments and statuses",
)
def get_admin_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    departments = db.query(Department).order_by(Department.id.asc()).all()
    total_students = db.query(func.count(User.id)).filter(User.role == "student").scalar() or 0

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


@router.get(
    "/complaints",
    response_model=list[ComplaintOut],
    summary="List all complaints across all departments with filtering",
)
def list_all_complaints(
    department_id: Optional[int] = Query(None, description="Filter by department ID"),
    status_filter: Optional[str] = Query(
        None, alias="status", description="Filter by complaint status"
    ),
    search: Optional[str] = Query(
        None, description="Search by complaint ID, student, or description"
    ),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = _complaint_query(db)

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
                User.full_name.ilike(term),
                User.email.ilike(term),
                User.student_roll_no.ilike(term),
            )
        )

    complaints = query.order_by(Complaint.created_at.desc()).all()
    return [serialize_complaint(c) for c in complaints]


@router.get(
    "/complaints/{complaint_code}",
    response_model=ComplaintOut,
    summary="Get full complaint details for admin",
)
def get_admin_complaint(
    complaint_code: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = (
        _complaint_query(db)
        .filter(Complaint.complaint_code == complaint_code)
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )
    return serialize_complaint(complaint)


@router.patch(
    "/complaints/{complaint_code}/reassign",
    response_model=ComplaintOut,
    summary="Reassign a complaint to another department",
)
def reassign_complaint_department(
    complaint_code: str,
    payload: ReassignDepartmentRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = (
        _complaint_query(db)
        .filter(Complaint.complaint_code == complaint_code)
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )

    target_dept = (
        db.query(Department)
        .filter(Department.id == payload.department_id)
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

    note = (
        payload.note
        or f"Reassigned by Admin from {old_dept_name} to {target_dept.name}."
    )
    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=complaint.status,
        new_status=complaint.status,
        old_department_name=old_dept_name,
        new_department_name=target_dept.name,
        note=note,
        updated_by_id=current_user.id,
        updated_by_name=current_user.full_name,
        updated_by_role="admin",
    )
    db.add(history)
    db.commit()

    refreshed = (
        _complaint_query(db)
        .filter(Complaint.id == complaint.id)
        .first()
    )
    return serialize_complaint(refreshed)


@router.patch(
    "/complaints/{complaint_code}/status",
    response_model=ComplaintOut,
    summary="Update complaint status from the Admin portal",
)
def admin_update_complaint_status(
    complaint_code: str,
    payload: StatusUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = (
        _complaint_query(db)
        .filter(Complaint.complaint_code == complaint_code)
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )

    old_status = complaint.status
    if old_status == payload.status and not payload.note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a new status or a note to record an update.",
        )

    complaint.status = payload.status
    complaint.updated_at = datetime.now(timezone.utc)

    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=payload.status,
        note=payload.note or f"Status updated by Admin from {old_status} to {payload.status}.",
        updated_by_id=current_user.id,
        updated_by_name=current_user.full_name,
        updated_by_role="admin",
    )
    db.add(history)
    db.commit()

    refreshed = (
        _complaint_query(db)
        .filter(Complaint.id == complaint.id)
        .first()
    )
    return serialize_complaint(refreshed)
