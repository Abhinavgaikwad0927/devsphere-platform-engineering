
import time
from urllib.parse import quote, urlparse

import requests

from app.core.config import settings


class JenkinsService:

    def __init__(self):
        self.base_url = settings.JENKINS_URL.rstrip("/")

        self.job_name = quote(
            settings.JENKINS_JOB_NAME,
            safe="",
        )

        self.job_url = (
            f"{self.base_url}/job/{self.job_name}"
        )

        self.session = requests.Session()

        self.session.auth = (
            settings.JENKINS_USERNAME,
            settings.JENKINS_API_TOKEN.get_secret_value(),
        )

    def close(self):
        self.session.close()

    def check_connection(self):
        response = self.session.get(
            f"{self.base_url}/api/json",
            timeout=15,
        )

        response.raise_for_status()

        return {
            "connected": True,
            "jenkins_url": self.base_url,
        }

    def trigger_build(
        self,
        environment: str,
        version: str,
    ):
        if environment not in ("dev", "qa"):
            raise ValueError("Unsupported environment")

        response = self.session.post(
            f"{self.job_url}/buildWithParameters",
            data={
                "ENVIRONMENT": environment,
                "APP_VERSION": version,
            },
            timeout=15,
            allow_redirects=False,
        )

        response.raise_for_status()

        if response.status_code != 201:
            raise RuntimeError(
                "Jenkins did not accept the build"
            )

        location = response.headers.get("Location")

        if not location:
            raise RuntimeError(
                "Jenkins queue location missing"
            )

        queue_path = urlparse(location).path

        if not queue_path.startswith("/queue/item/"):
            raise RuntimeError(
                "Unexpected Jenkins queue location"
            )

        return f"{self.base_url}{queue_path}"

    def wait_for_build_number(
        self,
        queue_url: str,
        timeout: int = 60,
    ):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            response = self.session.get(
                f"{queue_url.rstrip('/')}/api/json",
                timeout=10,
            )

            response.raise_for_status()
            data = response.json()

            if data.get("cancelled"):
                raise RuntimeError(
                    "Jenkins build was cancelled"
                )

            executable = data.get("executable")

            if executable:
                return executable["number"]

            time.sleep(2)

        raise TimeoutError(
            "Jenkins queue timeout"
        )

    def get_build_status(self, build_number: int):
        response = self.session.get(
            f"{self.job_url}/{build_number}/api/json",
            timeout=10,
        )

        response.raise_for_status()

        return response.json()

    def get_console_logs(self, build_number: int):
        response = self.session.get(
            f"{self.job_url}/{build_number}/consoleText",
            timeout=10,
        )

        response.raise_for_status()

        return response.text

