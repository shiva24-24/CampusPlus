"""Student Portal API routes."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.ai_agent import analyze_complaint
from app.auth import require_student, serialize_complaint
from app.database import get_db
from app.models import Complaint, ComplaintStatusHistory, Department, User
from app.schemas import ComplaintCreateRequest, ComplaintOut

router = APIRouter(prefix="/api/student", tags=["Student Portal"])


def _complaint_query(db: Session):
    return db.query(Complaint).options(
        joinedload(Complaint.student),
        joinedload(Complaint.department),
        joinedload(Complaint.status_history),
    )


@router.post(
    "/complaints",
    response_model=ComplaintOut,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a complaint and route it automatically via AI Agent",
)
def submit_complaint(
    payload: ComplaintCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    ai_result = analyze_complaint(payload.complaint_text)

    department = (
        db.query(Department)
        .filter(Department.name == ai_result.department)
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
        student_id=current_user.id,
        department_id=department.id,
        original_text=payload.complaint_text,
        clear_description=ai_result.clear_problem_description,
        ai_identified_department=ai_result.department,
        status="Assigned",
    )
    db.add(complaint)
    db.flush()  # Assigns primary key ID for deterministic unique code

    complaint.complaint_code = f"CP-{year}-{complaint.id:04d}"

    history_entry = ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=None,
        new_status="Assigned",
        old_department_name=None,
        new_department_name=department.name,
        note=(
            f"Complaint submitted and assigned to {department.name}."
        ),
        updated_by_id=current_user.id,
        updated_by_name=current_user.full_name,
        updated_by_role="student",
    )
    db.add(history_entry)
    db.commit()

    saved = (
        _complaint_query(db)
        .filter(Complaint.id == complaint.id)
        .first()
    )
    return serialize_complaint(saved)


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
        _complaint_query(db)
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
        _complaint_query(db)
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
