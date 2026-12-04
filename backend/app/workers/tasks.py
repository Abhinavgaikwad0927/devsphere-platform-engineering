
import time

from datetime import datetime, timezone
from sqlalchemy import update

from app.core.celery_app import celery_app
from app.core.database import SessionLocal

from app.models.job import Job
from app.models.approval import Approval

from app.schemas.approval import PlanSummary

from app.services.jenkins import JenkinsService
from app.services.terraform import TerraformService

from app.services.approval_service import (
    create_approval,
)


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

        job.logs += f"Jenkins queue: {queue_url}\n"
        db.commit()

        build_number = jenkins.wait_for_build_number(
            queue_url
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

            job.logs = prefix + console_logs[-100000:]
            db.commit()

            if not build.get("building", True):

                result = build.get("result")

                job.status = (
                    "success"
                    if result == "SUCCESS"
                    else "failed"
                )

                job.logs += f"\nJenkins result: {result}\n"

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


def execute_terraform_job(db, job):

    action = job.parameters.get("action")

    template = job.parameters.get("template")

    if job.environment != "dev":
        raise ValueError(
            "Unsupported Terraform environment"
        )

    if set(job.parameters) - {"action", "template"}:
        raise ValueError(
            "Unsupported Terraform parameters"
        )

    if action != "plan":
        raise ValueError(
            "Unsupported Terraform action"
        )

    if template != "local-sandbox":
        raise ValueError(
            "Unsupported Terraform template"
        )

    job.logs = (
        "DevSphere Terraform Execution\n"
        "==============================\n"
        f"Environment: {job.environment}\n"
        f"Template: {template}\n"
        f"Action: {action}\n"
        "Execution mode: Local sandbox\n"
        "AWS provisioning: Disabled\n\n"
        "Generating Terraform plan...\n"
    )

    db.commit()

    terraform = TerraformService()

    result = terraform.generate_plan(
        environment=job.environment
    )

    for step in result["logs"]:

        job.logs += (
            "\n================================\n"
            f"COMMAND: terraform {step['command']}\n"
            "================================\n"
        )

        job.logs += step["stdout"][-20000:] + "\n"

        if step["stderr"]:

            job.logs += (
                "\nSTDERR:\n"
                + step["stderr"][-10000:]
                + "\n"
            )

        job.logs += (
            f"Exit code: {step['return_code']}\n"
        )

        db.commit()

    if not result["success"]:

        job.status = "failed"

        job.logs += (
            "\nTerraform execution failed at: "
            f"{result.get('failed_step', 'unknown')}\n"
        )

        job.completed_at = datetime.now(timezone.utc)

        db.commit()

        return {
            "job_id": job.id,
            "status": "failed",
        }

    summary = PlanSummary(
        **result["plan_summary"]
    )

    job.logs += (
        "\nTerraform Plan Summary\n"
        "==============================\n"
        f"Resources to add: {summary.resources_to_add}\n"
        f"Resources to change: {summary.resources_to_change}\n"
        f"Resources to destroy: {summary.resources_to_destroy}\n"
        "\nTerraform plan completed successfully.\n"
        "No AWS resources were provisioned.\n"
        "Approval required. Apply remains disabled.\n"
    )

    job.status = "success"

    job.completed_at = datetime.now(timezone.utc)

    # Flush without committing so approval creation
    # and successful job status share one transaction.
    db.flush()

    approval = create_approval(
        db=db,
        job_id=job.id,
        requested_by="demo-developer",
        plan_summary=summary,
    )

    return {
        "job_id": job.id,
        "status": job.status,
        "execution_type": "local_sandbox",
        "approval_id": approval.id,
        "approval_status": approval.status,
    }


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

    job.logs += "Simulation completed successfully.\n"

    job.completed_at = datetime.now(timezone.utc)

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

            return execute_jenkins_pipeline(db, job)

        elif job.job_type == "terraform":

            return execute_terraform_job(db, job)

        return execute_simulated_job(db, job)

    except Exception as error:

        db.rollback()

        job = db.get(Job, job_id)

        if job and job.status == "running":

            job.status = "failed"

            job.completed_at = datetime.now(
                timezone.utc
            )

            job.logs = (
                (job.logs or "")
                + "\nExecution failed: "
                + type(error).__name__
                + "\nCheck backend worker logs."
            )

            db.commit()

        raise

    finally:
        db.close()

