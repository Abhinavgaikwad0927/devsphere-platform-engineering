
from datetime import datetime
from typing import Literal, Any

from pydantic import BaseModel, Field, ConfigDict


class JobCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    job_type: Literal[
        "pipeline",
        "terraform",
        "ansible",
        "kubernetes"
    ]

    environment: Literal[
        "dev",
        "qa",
        "prod"
    ] = "dev"

    parameters: dict[str, Any] = Field(
        default_factory=dict
    )


class JobResponse(BaseModel):
    id: str
    name: str
    job_type: str
    environment: str
    status: str
    parameters: dict[str, Any]
    logs: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

