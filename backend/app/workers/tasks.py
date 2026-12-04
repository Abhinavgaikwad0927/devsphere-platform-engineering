
import time
from datetime import datetime, timezone

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.job import Job


@celery_app.task(name="devsphere.execute_job")
def execute_job(job_id: str):

    db = SessionLocal()

    try:
        job = db.get(Job, job_id)

        if job is None:
            return {"error": "Job not found"}

        if job.status != "pending":
            return {"status": "skipped"}

        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        job.logs = "Simulation started.\n"

        db.commit()

        steps = [
            "Validating job parameters",
            "Preparing execution environment",
            "Simulating job execution",
            "Verifying simulated results",
        ]

        for step in steps:
            job.logs += f"{step}\n"
            db.commit()

            time.sleep(3)

        job.status = "success"
        job.completed_at = datetime.now(timezone.utc)
        job.logs += "Simulation completed successfully.\n"

        db.commit()

        return {
            "job_id": job_id,
            "status": "success",
            "simulated": True,
        }

    except Exception:
        db.rollback()

        job = db.get(Job, job_id)

        if job:
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.logs = (job.logs or "") + "\nExecution failed."

            db.commit()

        raise

    finally:
        db.close()

