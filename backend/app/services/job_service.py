
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.schemas.job import JobCreate


def create_job(db: Session, job_data: JobCreate):
    job = Job(
        name=job_data.name,
        job_type=job_data.job_type,
        environment=job_data.environment,
        parameters=job_data.parameters,
        status="pending",
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    except Exception:
        db.rollback()
        raise


def get_jobs(
    db: Session,
    skip: int = 0,
    limit: int = 100
):
    statement = (
        select(Job)
        .order_by(Job.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


def get_job(db: Session, job_id: str):
    return db.get(Job, job_id)

