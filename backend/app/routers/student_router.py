"""Student Portal API routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_student
from app.db.database import get_db
from app.models import Complaint, User
from app.schemas import ComplaintCreateRequest, ComplaintOut
from app.services.complaint_service import (
    base_complaint_query,
    create_student_complaint,
    serialize_complaint,
)

router = APIRouter(prefix="/api/student", tags=["Student Portal"])


@router.post(
    "/complaints",
    response_model=ComplaintOut,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a complaint and route it automatically",
)
def submit_complaint(
    payload: ComplaintCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return create_student_complaint(db, current_user, payload.complaint_text)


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
