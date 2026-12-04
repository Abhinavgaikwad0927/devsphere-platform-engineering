
import time

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import requests


BASE_URL = "http://127.0.0.1:8000"


def create_terraform_job():

    response = requests.post(
        f"{BASE_URL}/api/jobs",
        json={
            "name": "Concurrent Approval Security Test",
            "job_type": "terraform",
            "environment": "dev",
            "parameters": {
                "action": "plan",
                "template": "local-sandbox",
            },
        },
        timeout=15,
    )

    response.raise_for_status()

    return response.json()["id"]


def wait_for_approval(job_id):

    deadline = time.monotonic() + 300

    while time.monotonic() < deadline:

        job_response = requests.get(
            f"{BASE_URL}/api/jobs/{job_id}",
            timeout=10,
        )

        job_response.raise_for_status()

        job = job_response.json()

        if job["status"] == "failed":
            raise RuntimeError(
                "Terraform test job failed"
            )

        response = requests.get(
            f"{BASE_URL}/api/approvals/job/{job_id}",
            timeout=10,
        )

        if response.status_code == 200:

            approval = response.json()

            if approval["status"] != "pending":
                raise RuntimeError(
                    "Expected pending approval"
                )

            return approval["id"]

        if response.status_code != 404:
            response.raise_for_status()

        time.sleep(2)

    raise TimeoutError(
        "Approval was not generated"
    )


def submit_review(
    approval_id,
    decision,
    barrier,
):

    barrier.wait(timeout=10)

    response = requests.post(
        f"{BASE_URL}/api/approvals/"
        f"{approval_id}/review",
        json={
            "decision": decision,
            "comments": (
                f"Concurrent test: {decision}"
            ),
        },
        timeout=15,
    )

    return {
        "decision": decision,
        "status_code": response.status_code,
        "response": response.json(),
    }


def main():

    print("Creating Terraform test job...")

    job_id = create_terraform_job()

    print("Job ID:", job_id)

    approval_id = wait_for_approval(job_id)

    print("Approval ID:", approval_id)

    barrier = Barrier(2)

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first = executor.submit(
            submit_review,
            approval_id,
            "approved",
            barrier,
        )

        second = executor.submit(
            submit_review,
            approval_id,
            "rejected",
            barrier,
        )

        results = [
            first.result(),
            second.result(),
        ]

    for result in results:

        print(
            result["decision"],
            "-> HTTP",
            result["status_code"],
        )

    status_codes = sorted(
        result["status_code"]
        for result in results
    )

    if status_codes != [200, 409]:

        raise RuntimeError(
            f"Unexpected results: {status_codes}"
        )

    response = requests.get(
        f"{BASE_URL}/api/approvals/{approval_id}",
        timeout=10,
    )

    response.raise_for_status()

    final_approval = response.json()

    winner = next(
        result
        for result in results
        if result["status_code"] == 200
    )

    if final_approval["status"] != winner["decision"]:

        raise RuntimeError(
            "Approval decision was overwritten"
        )

    print(
        "Final approval status:",
        final_approval["status"],
    )

    print(
        "PASS: Concurrent approval protection verified."
    )


if __name__ == "__main__":
    main()

