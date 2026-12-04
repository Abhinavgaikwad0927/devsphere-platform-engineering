
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from sqlalchemy.orm import Session

from app.core.database import get_db

from app.schemas.approval import (
    ApprovalDecision,
    ApprovalResponse,
)

from app.services import approval_service

from app.services.approval_service import (
    ApprovalNotFoundError,
    ApprovalConflictError,
    ApprovalPermissionError,
)


router = APIRouter(
    prefix="/api/approvals",
    tags=["Approvals"],
)


# Temporary development identity.
# Replace with authenticated identity in Phase 7.
def get_current_reviewer():
    return "demo-reviewer"


@router.get(
    "",
    response_model=list[ApprovalResponse],
)
def list_approvals(
    status: Literal[
        "pending",
        "approved",
        "rejected",
    ] | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
):

    return approval_service.get_approvals(
        db=db,
        status=status,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/job/{job_id}",
    response_model=ApprovalResponse,
)
def get_job_approval(
    job_id: str,
    db: Session = Depends(get_db),
):

    approval = approval_service.get_approval_by_job(
        db=db,
        job_id=job_id,
    )

    if approval is None:

        raise HTTPException(
            status_code=404,
            detail="Approval not found for this job",
        )

    return approval


@router.get(
    "/{approval_id}",
    response_model=ApprovalResponse,
)
def get_approval(
    approval_id: str,
    db: Session = Depends(get_db),
):

    try:

        return approval_service.get_approval(
            db=db,
            approval_id=approval_id,
        )

    except ApprovalNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error


@router.post(
    "/{approval_id}/review",
    response_model=ApprovalResponse,
)
def review_approval(
    approval_id: str,
    decision: ApprovalDecision,
    db: Session = Depends(get_db),
    reviewer: str = Depends(get_current_reviewer),
):

    try:

        return approval_service.review_approval(
            db=db,
            approval_id=approval_id,
            reviewed_by=reviewer,
            decision=decision,
        )

    except ApprovalNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error),
        ) from error

    except ApprovalPermissionError as error:

        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error

    except ApprovalConflictError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

