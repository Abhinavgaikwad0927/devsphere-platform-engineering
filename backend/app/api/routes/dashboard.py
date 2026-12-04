
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.job import Job


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)


@router.get("")
def dashboard(db: Session = Depends(get_db)):
    statement = (
        select(Job.status, func.count(Job.id))
        .group_by(Job.status)
    )

    counts = dict(db.execute(statement).all())

    return {
        "total_executions": sum(counts.values()),
        "successful_jobs": counts.get("success", 0),
        "running_jobs": counts.get("running", 0),
        "failed_jobs": counts.get("failed", 0),
        "pending_jobs": counts.get("pending", 0),
    }

