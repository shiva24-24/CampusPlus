"""Department Portal API routes (strictly scoped to the staff member's department)."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.auth import require_department, serialize_complaint
from app.database import get_db
from app.models import Complaint, ComplaintStatusHistory, User, VALID_STATUSES
from app.schemas import ComplaintOut, StatusUpdateRequest

router = APIRouter(prefix="/api/department", tags=["Department Portal"])


def _complaint_query(db: Session):
    return db.query(Complaint).options(
        joinedload(Complaint.student),
        joinedload(Complaint.department),
        joinedload(Complaint.status_history),
    )


@router.get(
    "/complaints",
    response_model=list[ComplaintOut],
    summary="List complaints assigned specifically to the logged-in department",
)
def list_department_complaints(
    status_filter: Optional[str] = Query(
        None, alias="status", description="Filter by status"
    ),
    search: Optional[str] = Query(
        None, description="Search by complaint ID, student, or text"
    ),
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    query = _complaint_query(db).filter(
        Complaint.department_id == current_user.department_id
    )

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
    summary="Get a single complaint assigned to the logged-in department",
)
def get_department_complaint(
    complaint_code: str,
    current_user: User = Depends(require_department),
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
    if complaint.department_id != current_user.department_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access complaints assigned to your department.",
        )
    return serialize_complaint(complaint)


@router.patch(
    "/complaints/{complaint_code}/status",
    response_model=ComplaintOut,
    summary="Update complaint status and record progress note in history",
)
def update_department_complaint_status(
    complaint_code: str,
    payload: StatusUpdateRequest,
    current_user: User = Depends(require_department),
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
    if complaint.department_id != current_user.department_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update complaints assigned to your department.",
        )

    old_status = complaint.status
    if old_status == payload.status and not payload.note:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a new status or a progress note to record an update.",
        )

    complaint.status = payload.status
    complaint.updated_at = datetime.now(timezone.utc)

    history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=payload.status,
        note=payload.note or f"Status updated from {old_status} to {payload.status}.",
        updated_by_id=current_user.id,
        updated_by_name=current_user.full_name,
        updated_by_role="department",
    )
    db.add(history)
    db.commit()

    refreshed = (
        _complaint_query(db)
        .filter(Complaint.id == complaint.id)
        .first()
    )
    return serialize_complaint(refreshed)
