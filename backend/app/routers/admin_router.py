"""Admin Portal API routes for centralized monitoring and reassignment."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.db.database import get_db
from app.models import Complaint, User
from app.schemas import (
    AdminStatsOut,
    ComplaintOut,
    ReassignDepartmentRequest,
    StatusUpdateRequest,
)
from app.services.complaint_service import (
    apply_complaint_filters,
    base_complaint_query,
    compute_admin_stats,
    get_complaint_or_404,
    reassign_complaint_department,
    serialize_complaint,
    update_complaint_status,
)

router = APIRouter(prefix="/api/admin", tags=["Admin Portal"])


@router.get(
    "/stats",
    response_model=AdminStatsOut,
    summary="Get centralized complaint statistics across all departments and statuses",
)
def get_admin_stats(
    _current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return compute_admin_stats(db)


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
    _current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = apply_complaint_filters(
        base_complaint_query(db),
        department_id=department_id,
        status_filter=status_filter,
        search=search,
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
    _current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return serialize_complaint(get_complaint_or_404(db, complaint_code))


@router.patch(
    "/complaints/{complaint_code}/reassign",
    response_model=ComplaintOut,
    summary="Reassign a complaint to another department",
)
def reassign_complaint(
    complaint_code: str,
    payload: ReassignDepartmentRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = get_complaint_or_404(db, complaint_code)
    return reassign_complaint_department(
        db, complaint, current_user, payload.department_id, payload.note
    )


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
    complaint = get_complaint_or_404(db, complaint_code)
    return update_complaint_status(
        db, complaint, current_user, payload.status, payload.note
    )
