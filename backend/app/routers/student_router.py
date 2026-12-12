"""Student Portal API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_student
from app.db.database import get_db
from app.models import Complaint, User
from app.schemas import (
    BookSlotRequest,
    ComplaintCreateRequest,
    ComplaintOut,
    CounsellingSlotOut,
    FollowUpRequest,
)
from app.services.complaint_service import (
    base_complaint_query,
    book_counselling_slot,
    create_student_complaint,
    list_available_counselling_slots,
    request_followup_session,
    serialize_complaint,
)

router = APIRouter(prefix="/api/student", tags=["Student Portal"])


@router.post(
    "/complaints",
    response_model=ComplaintOut,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a complaint or mental health support request",
)
def submit_complaint(
    payload: ComplaintCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return create_student_complaint(
        db,
        current_user,
        payload.complaint_text,
        preferred_department=payload.preferred_department,
    )


@router.get(
    "/complaints",
    response_model=list[ComplaintOut],
    summary="List all complaints submitted by the logged-in student",
)
def list_my_complaints(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    complaints = (
        base_complaint_query(db)
        .filter(Complaint.student_id == current_user.id)
        .order_by(Complaint.created_at.desc())
        .all()
    )
    return [serialize_complaint(c) for c in complaints]


@router.get(
    "/complaints/{complaint_code}",
    response_model=ComplaintOut,
    summary="Get details and status history of a student's own complaint",
)
def get_my_complaint(
    complaint_code: str,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    complaint = (
        base_complaint_query(db)
        .filter(
            Complaint.complaint_code == complaint_code,
            Complaint.student_id == current_user.id,
        )
        .first()
    )
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )
    return serialize_complaint(complaint)


@router.get(
    "/counselling/slots",
    response_model=list[CounsellingSlotOut],
    summary="List available counselling appointment slots",
)
def get_available_counselling_slots(
    _current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return list_available_counselling_slots(db)


@router.post(
    "/complaints/{complaint_code}/book-slot",
    response_model=ComplaintOut,
    summary="Book an available counselling slot for a Mental Health Support request",
)
def book_slot_for_complaint(
    complaint_code: str,
    payload: BookSlotRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return book_counselling_slot(db, current_user, complaint_code, payload.slot_id)


@router.post(
    "/complaints/{complaint_code}/follow-up",
    response_model=ComplaintOut,
    summary="Request a follow-up counselling appointment",
)
def request_followup_for_complaint(
    complaint_code: str,
    payload: FollowUpRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return request_followup_session(db, current_user, complaint_code, payload.note)
