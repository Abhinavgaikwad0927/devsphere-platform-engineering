
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.job import JobCreate, JobResponse
from app.services import job_service
from app.workers.tasks import execute_job


router = APIRouter(
    prefix="/api/jobs",
    tags=["Jobs"],
)


@router.post(
    "",
    response_model=JobResponse,
    status_code=201,
)
def create_job(
    job: JobCreate,
    db: Session = Depends(get_db),
):
    new_job = job_service.create_job(db, job)

    try:
        execute_job.delay(new_job.id)

    except Exception:
        new_job.status = "failed"
        new_job.logs = "Unable to queue job."
        new_job.completed_at = datetime.now(timezone.utc)

        db.commit()

        raise HTTPException(
            status_code=503,
            detail="Job queue unavailable",
        )

    return new_job


@router.get(
    "",
    response_model=list[JobResponse],
)
def list_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return job_service.get_jobs(db, skip, limit)


@router.get(
    "/{job_id}",
    response_model=JobResponse,
)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
):
    job = job_service.get_job(db, job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job

