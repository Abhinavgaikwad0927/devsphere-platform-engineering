
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.approval import Approval
from app.models.job import Job

from app.schemas.approval import (
    ApprovalDecision,
    PlanSummary,
)


class ApprovalError(Exception):
    pass


class ApprovalNotFoundError(ApprovalError):
    pass


class ApprovalConflictError(ApprovalError):
    pass


class ApprovalPermissionError(ApprovalError):
    pass


def create_approval(
    db: Session,
    job_id: str,
    requested_by: str,
    plan_summary: PlanSummary,
):

    job = db.get(Job, job_id)

    if job is None:
        raise ApprovalNotFoundError(
            "Job not found"
        )

    if job.job_type != "terraform":
        raise ApprovalConflictError(
            "Only Terraform jobs require approval"
        )

    if job.environment != "dev":
        raise ApprovalConflictError(
            "Only development jobs are supported"
        )

    if job.status != "success":
        raise ApprovalConflictError(
            "Terraform plan must complete successfully"
        )

    if job.parameters.get("action") != "plan":
        raise ApprovalConflictError(
            "Only Terraform plan jobs are supported"
        )

    if job.parameters.get("template") != "local-sandbox":
        raise ApprovalConflictError(
            "Unsupported infrastructure template"
        )

    existing = db.scalar(
        select(Approval).where(
            Approval.job_id == job_id
        )
    )

    if existing is not None:
        raise ApprovalConflictError(
            "Approval already exists for this job"
        )

    approval = Approval(
        job_id=job_id,
        status="pending",
        requested_by=requested_by,
        plan_summary=plan_summary.model_dump(),
    )

    try:

        db.add(approval)

        db.commit()

        db.refresh(approval)

        return approval

    except IntegrityError as error:

        db.rollback()

        raise ApprovalConflictError(
            "Approval could not be created"
        ) from error

    except Exception:

        db.rollback()

        raise


def get_approvals(
    db: Session,
    status: str | None = None,
    skip: int = 0,
    limit: int = 100,
):

    statement = select(Approval)

    if status is not None:

        statement = statement.where(
            Approval.status == status
        )

    statement = (
        statement
        .order_by(Approval.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


def get_approval(
    db: Session,
    approval_id: str,
):

    approval = db.get(
        Approval,
        approval_id,
    )

    if approval is None:

        raise ApprovalNotFoundError(
            "Approval not found"
        )

    return approval


def get_approval_by_job(
    db: Session,
    job_id: str,
):

    return db.scalar(
        select(Approval).where(
            Approval.job_id == job_id
        )
    )


def review_approval(
    db: Session,
    approval_id: str,
    reviewed_by: str,
    decision: ApprovalDecision,
):

    approval = get_approval(
        db,
        approval_id,
    )

    if approval.status != "pending":

        raise ApprovalConflictError(
            "Approval has already been reviewed"
        )

    if approval.requested_by == reviewed_by:

        raise ApprovalPermissionError(
            "Self-approval is not allowed"
        )

    try:

        result = db.execute(
            update(Approval)
            .where(
                Approval.id == approval_id,
                Approval.status == "pending",
                Approval.requested_by != reviewed_by,
            )
            .values(
                status=decision.decision,
                reviewed_by=reviewed_by,
                comments=decision.comments,
                reviewed_at=datetime.now(timezone.utc),
            )
        )

        if result.rowcount != 1:

            raise ApprovalConflictError(
                "Approval is no longer available for review"
            )

        db.commit()

        db.refresh(approval)

        return approval

    except Exception:

        db.rollback()

        raise

