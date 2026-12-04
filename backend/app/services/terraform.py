
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class TerraformService:

    def __init__(self):
        self.terraform_binary = shutil.which("terraform")

        if not self.terraform_binary:
            raise RuntimeError("Terraform is not installed")

        self.project_root = Path(__file__).resolve().parents[3]

        self.template_path = (
            self.project_root
            / "infrastructure"
            / "terraform"
            / "sandbox"
            / "main.tf"
        )

    def _execute(self, arguments, working_directory):

        command = [self.terraform_binary, *arguments]

        # Restrict environment variables for local execution.
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(working_directory),
            "TF_IN_AUTOMATION": "true",
            "TF_INPUT": "false",
        }

        result = subprocess.run(
            command,
            cwd=working_directory,
            capture_output=True,
            text=True,
            timeout=120,
            shell=False,
            env=environment,
        )

        return {
            "command": " ".join(arguments),
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }

    def get_version(self):

        with tempfile.TemporaryDirectory(
            prefix="devsphere-tf-"
        ) as workspace:

            return self._execute(
                ["version", "-json"],
                Path(workspace),
            )

    def generate_plan(self, environment="dev"):

        if environment != "dev":
            raise ValueError(
                "Only the development environment is supported"
            )

        if not self.template_path.is_file():
            raise FileNotFoundError(
                "Terraform sandbox template not found"
            )

        logs = []

        with tempfile.TemporaryDirectory(
            prefix="devsphere-tf-"
        ) as workspace:

            workspace_path = Path(workspace)

            shutil.copy2(
                self.template_path,
                workspace_path / "main.tf",
            )

            operations = [
                [
                    "init",
                    "-backend=false",
                    "-input=false",
                    "-no-color",
                ],
                [
                    "validate",
                    "-no-color",
                ],
                [
                    "plan",
                    "-input=false",
                    "-no-color",
                    "-var=project_name=devsphere",
                    "-var=environment=dev",
                ],
            ]

            for operation in operations:

                result = self._execute(
                    operation,
                    workspace_path,
                )

                logs.append(result)

                if not result["success"]:
                    return {
                        "success": False,
                        "environment": environment,
                        "failed_step": operation[0],
                        "logs": logs,
                    }

            return {
                "success": True,
                "environment": environment,
                "execution_type": "local_sandbox",
                "logs": logs,
            }

