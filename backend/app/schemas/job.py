
import re

from datetime import datetime
from typing import Literal, Any

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator,
)


class JobCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(
        min_length=1,
        max_length=200,
    )

    job_type: Literal[
        "pipeline",
        "terraform",
        "ansible",
        "kubernetes",
    ]

    environment: Literal["dev", "qa"] = "dev"

    parameters: dict[str, Any] = Field(
        default_factory=dict
    )

    @model_validator(mode="after")
    def validate_parameters(self):

        if self.job_type == "pipeline":

            if self.environment != "dev":
                raise ValueError(
                    "Jenkins execution is restricted to dev"
                )

            allowed_keys = {
                "application",
                "version",
            }

            if set(self.parameters) - allowed_keys:
                raise ValueError(
                    "Unsupported pipeline parameters"
                )

            application = self.parameters.get(
                "application", "nginx"
            )

            version = self.parameters.get(
                "version", "1.0.0"
            )

            if application != "nginx":
                raise ValueError(
                    "Unsupported application"
                )

            if not isinstance(version, str):
                raise ValueError(
                    "Version must be a string"
                )

            if len(version) > 32:
                raise ValueError(
                    "Version is too long"
                )

            if not re.fullmatch(
                r"[0-9]+\.[0-9]+\.[0-9]+",
                version,
            ):
                raise ValueError(
                    "Version must use format X.Y.Z"
                )

        elif self.job_type == "terraform":

            if self.environment != "dev":
                raise ValueError(
                    "Terraform execution is restricted to dev"
                )

            allowed_keys = {
                "action",
                "template",
            }

            if set(self.parameters) - allowed_keys:
                raise ValueError(
                    "Unsupported Terraform parameters"
                )

            action = self.parameters.get(
                "action", "plan"
            )

            template = self.parameters.get(
                "template", "local-sandbox"
            )

            if action != "plan":
                raise ValueError(
                    "Only Terraform plan is supported"
                )

            if template != "local-sandbox":
                raise ValueError(
                    "Unsupported infrastructure template"
                )

            self.parameters = {
                "action": action,
                "template": template,
            }

        return self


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

    model_config = ConfigDict(
        from_attributes=True
    )

