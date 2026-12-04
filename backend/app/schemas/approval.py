
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator,
)


class PlanSummary(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    template: Literal[
        "local-sandbox"
    ] = "local-sandbox"

    environment: Literal["dev"] = "dev"

    resources_to_add: int = Field(ge=0)

    resources_to_change: int = Field(ge=0)

    resources_to_destroy: int = Field(ge=0)


class ApprovalDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    decision: Literal[
        "approved",
        "rejected",
    ]

    comments: str | None = Field(
        default=None,
        max_length=2000,
    )

    @model_validator(mode="after")
    def validate_comments(self):

        if self.comments is not None:

            self.comments = (
                self.comments.strip() or None
            )

        if (
            self.decision == "rejected"
            and not self.comments
        ):

            raise ValueError(
                "Rejection requires a reason"
            )

        return self


class ApprovalResponse(BaseModel):

    id: str
    job_id: str

    status: Literal[
        "pending",
        "approved",
        "rejected",
    ]

    requested_by: str
    reviewed_by: str | None
    comments: str | None
    plan_summary: PlanSummary
    created_at: datetime
    reviewed_at: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )

