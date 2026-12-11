"""Admin analytics response schemas."""

from pydantic import BaseModel


class DepartmentStatOut(BaseModel):
    department_id: int
    department_name: str
    department_code: str
    total: int
    assigned: int
    under_review: int
    in_progress: int
    resolved: int


class AdminStatsOut(BaseModel):
    total_complaints: int
    assigned: int
    under_review: int
    in_progress: int
    resolved: int
    total_students: int
    departments: list[DepartmentStatOut]
