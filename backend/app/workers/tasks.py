
import time

from datetime import datetime, timezone

from sqlalchemy import update

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.job import Job
from app.services.jenkins import JenkinsService


def execute_jenkins_pipeline(db, job):

    jenkins = JenkinsService()

    try:

        job.logs = "Connecting to Jenkins...\n"
        db.commit()

        jenkins.check_connection()

        queue_url = jenkins.trigger_build(
            environment=job.environment,
            version=job.parameters.get(
                "version", "1.0.0"
            ),
        )

        job.logs += (
            f"Jenkins queue: {queue_url}\n"
        )
        db.commit()

        build_number = (
            jenkins.wait_for_build_number(
                queue_url
            )
        )

        prefix = (
            f"Jenkins build number: {build_number}\n"
            f"Environment: {job.environment}\n"
            "------------------------------\n"
        )

        job.logs = prefix
        db.commit()

        deadline = time.monotonic() + 180

        while time.monotonic() < deadline:

            build = jenkins.get_build_status(
                build_number
            )

            console_logs = jenkins.get_console_logs(
                build_number
            )

            job.logs = (
                prefix + console_logs[-100000:]
            )

            db.commit()

            if not build.get("building", True):

                result = build.get("result")

                job.status = (
                    "success"
                    if result == "SUCCESS"
                    else "failed"
                )

                job.logs += (
                    f"\nJenkins result: {result}\n"
                )

                job.completed_at = datetime.now(
                    timezone.utc
                )

                db.commit()

                return {
                    "job_id": job.id,
                    "build_number": build_number,
                    "status": job.status,
                }

            time.sleep(3)

        raise TimeoutError(
            "Jenkins monitoring timed out"
        )

    finally:

        jenkins.close()


def execute_simulated_job(db, job):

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

    job.logs += (
        "Simulation completed successfully.\n"
    )

    job.completed_at = datetime.now(
        timezone.utc
    )

    db.commit()

    return {
        "job_id": job.id,
        "status": "success",
        "simulated": True,
    }


@celery_app.task(name="devsphere.execute_job")
def execute_job(job_id: str):

    db = SessionLocal()

    try:

        claim = db.execute(
            update(Job)
            .where(
                Job.id == job_id,
                Job.status == "pending",
            )
            .values(
                status="running",
                started_at=datetime.now(timezone.utc),
                logs="Execution started.\n",
            )
        )

        db.commit()

        if claim.rowcount != 1:
            return {"status": "skipped"}

        job = db.get(Job, job_id)

        if job.job_type == "pipeline":

            if job.environment != "dev":
                raise ValueError(
                    "Unsupported Jenkins environment"
                )

            return execute_jenkins_pipeline(
                db, job
            )

        return execute_simulated_job(
            db, job
        )

    except Exception as error:

        db.rollback()

        job = db.get(Job, job_id)

        if job:

            job.status = "failed"

            job.completed_at = datetime.now(
                timezone.utc
            )

            job.logs = (
                (job.logs or "")
                + "\nExecution failed: "
                + type(error).__name__
                + "\nCheck backend and Jenkins logs."
            )

            db.commit()

        raise

    finally:

        db.close()

