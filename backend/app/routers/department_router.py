"""Department Portal API routes (strictly scoped to the staff member's department)."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_department
from app.db.database import get_db
from app.models import Complaint, User
from app.schemas import (
    AssignCounsellorRequest,
    ComplaintOut,
    CompleteSessionRequest,
    CounsellingSlotCreateRequest,
    CounsellingSlotOut,
    StatusUpdateRequest,
)
from app.services.complaint_service import (
    apply_complaint_filters,
    assign_counsellor_to_complaint,
    base_complaint_query,
    complete_counselling_session,
    create_counselling_slot,
    delete_counselling_slot,
    get_complaint_or_404,
    list_department_counselling_slots,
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


@router.patch(
    "/complaints/{complaint_code}/assign-counsellor",
    response_model=ComplaintOut,
    summary="Assign a counsellor to a Mental Health Support request",
)
def assign_counsellor(
    complaint_code: str,
    payload: AssignCounsellorRequest,
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    complaint = get_complaint_or_404(db, complaint_code)
    _ensure_department_ownership(complaint, current_user)
    return assign_counsellor_to_complaint(
        db, complaint, current_user, payload.counsellor_name, payload.note
    )


@router.get(
    "/counselling/slots",
    response_model=list[CounsellingSlotOut],
    summary="List all counselling slots managed by the Mental Health Support Department",
)
def list_department_slots(
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    return list_department_counselling_slots(db, current_user)


@router.post(
    "/counselling/slots",
    response_model=CounsellingSlotOut,
    status_code=status.HTTP_201_CREATED,
    summary="Publish a new available counselling slot",
)
def publish_counselling_slot(
    payload: CounsellingSlotCreateRequest,
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    return create_counselling_slot(
        db,
        current_user,
        counsellor_name=payload.counsellor_name,
        slot_date=payload.slot_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        session_mode=payload.session_mode,
    )


@router.delete(
    "/counselling/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an unbooked counselling slot",
)
def remove_counselling_slot(
    slot_id: int,
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    delete_counselling_slot(db, current_user, slot_id)


@router.patch(
    "/counselling/slots/{slot_id}/complete",
    response_model=CounsellingSlotOut,
    summary="Mark a booked counselling session complete with confidential progress notes",
)
def complete_slot_session(
    slot_id: int,
    payload: CompleteSessionRequest,
    current_user: User = Depends(require_department),
    db: Session = Depends(get_db),
):
    return complete_counselling_session(
        db,
        current_user,
        slot_id,
        payload.session_notes,
        payload.mark_resolved,
    )
