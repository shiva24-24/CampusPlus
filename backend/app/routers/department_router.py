"""Department Portal API routes (strictly scoped to the staff member's department)."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_department
from app.db.database import get_db
from app.models import Complaint, User
from app.schemas import ComplaintOut, StatusUpdateRequest
from app.services.complaint_service import (
    apply_complaint_filters,
    base_complaint_query,
    get_complaint_or_404,
    serialize_complaint,
    update_complaint_status,
)

router = APIRouter(prefix="/api/department", tags=["Department Portal"])


def _ensure_department_ownership(complaint: Complaint, staff_user: User) -> None:
    if complaint.department_id != staff_user.department_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access complaints assigned to your department.",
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
    query = apply_complaint_filters(
        base_complaint_query(db),
        department_id=current_user.department_id,
        status_filter=status_filter,
        search=search,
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
    complaint = get_complaint_or_404(db, complaint_code)
    _ensure_department_ownership(complaint, current_user)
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
    complaint = get_complaint_or_404(db, complaint_code)
    _ensure_department_ownership(complaint, current_user)
    return update_complaint_status(
        db, complaint, current_user, payload.status, payload.note
    )
