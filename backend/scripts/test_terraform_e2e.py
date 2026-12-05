
import time
import uuid

import requests


BASE_URL = "http://127.0.0.1:8000"

RUN_ID = uuid.uuid4().hex[:8]

PASSED = []


def check(condition, message):

    if not condition:
        raise AssertionError(message)


def passed(test_id, description):

    PASSED.append(test_id)

    print(f"[PASS] {test_id}: {description}")


def request(method, path, expected_status=200, **kwargs):

    response = requests.request(
        method,
        f"{BASE_URL}{path}",
        timeout=15,
        **kwargs,
    )

    check(
        response.status_code == expected_status,
        (
            f"{method} {path}: "
            f"Expected HTTP {expected_status}, "
            f"received HTTP {response.status_code}"
        ),
    )

    return response.json()


def create_terraform_job(label):

    return request(
        "POST",
        "/api/jobs",
        expected_status=201,
        json={
            "name": f"E2E-{RUN_ID}-{label}",
            "job_type": "terraform",
            "environment": "dev",
            "parameters": {
                "action": "plan",
                "template": "local-sandbox",
            },
        },
    )


def wait_for_job(job_id, timeout=300):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        job = request(
            "GET",
            f"/api/jobs/{job_id}",
        )

        if job["status"] == "success":
            return job

        if job["status"] == "failed":

            raise RuntimeError(
                f"Job failed: {job_id}. "
                "Inspect its execution logs."
            )

        time.sleep(2)

    raise TimeoutError(
        f"Job timed out: {job_id}"
    )


def get_approval(job_id):

    return request(
        "GET",
        f"/api/approvals/job/{job_id}",
    )


def review_approval(
    approval_id,
    decision,
    comments,
    expected_status=200,
):

    return request(
        "POST",
        f"/api/approvals/{approval_id}/review",
        expected_status=expected_status,
        json={
            "decision": decision,
            "comments": comments,
        },
    )


def test_blocked_request(
    action,
    environment="dev",
):

    request(
        "POST",
        "/api/jobs",
        expected_status=422,
        json={
            "name": f"E2E-{RUN_ID}-blocked",
            "job_type": "terraform",
            "environment": environment,
            "parameters": {
                "action": action,
                "template": "local-sandbox",
            },
        },
    )


def main():

    print("=" * 60)
    print("DEVSPHERE TERRAFORM END-TO-END TEST")
    print("Run ID:", RUN_ID)
    print("=" * 60)

    # E2E-01: Backend connectivity

    health = request("GET", "/health")

    check(
        health["status"] == "healthy",
        "Backend health check failed",
    )

    passed("E2E-01", "Backend connectivity")

    # E2E-02: Submit Terraform job

    job = create_terraform_job("approve")

    job_id = job["id"]

    print("Terraform job ID:", job_id)

    passed("E2E-02", "Terraform job submitted")

    # E2E-03: Wait for real execution

    completed_job = wait_for_job(job_id)

    check(
        completed_job["status"] == "success",
        "Terraform execution unsuccessful",
    )

    check(
        "Terraform plan completed successfully"
        in (completed_job["logs"] or ""),
        "Terraform execution confirmation missing",
    )

    passed("E2E-03", "Terraform execution successful")

    # E2E-04: Verify automatic approval

    approval = get_approval(job_id)

    approval_id = approval["id"]

    check(
        approval["status"] == "pending",
        "Approval must initially be pending",
    )

    check(
        approval["job_id"] == job_id,
        "Approval linked to incorrect job",
    )

    check(
        approval["reviewed_by"] is None,
        "Pending approval already has a reviewer",
    )

    passed("E2E-04", "Automatic approval generated")

    # E2E-05: Verify actual plan summary

    summary = approval["plan_summary"]

    expected_summary = {
        "template": "local-sandbox",
        "environment": "dev",
        "resources_to_add": 1,
        "resources_to_change": 0,
        "resources_to_destroy": 0,
    }

    check(
        summary == expected_summary,
        f"Unexpected plan summary: {summary}",
    )

    passed("E2E-05", "Terraform plan summary verified")

    # E2E-06: Approve request

    approved = review_approval(
        approval_id,
        "approved",
        "End-to-end approval test",
    )

    check(
        approved["status"] == "approved",
        "Approval decision not recorded",
    )

    check(
        approved["reviewed_by"] == "demo-reviewer",
        "Incorrect reviewer identity",
    )

    check(
        approved["reviewed_at"] is not None,
        "Review timestamp missing",
    )

    passed("E2E-06", "Approval workflow successful")

    # E2E-07: Prevent duplicate review

    review_approval(
        approval_id,
        "rejected",
        "Duplicate review test",
        expected_status=409,
    )

    passed("E2E-07", "Duplicate review blocked")

    # E2E-08: Test rejection workflow

    rejected_job = create_terraform_job("reject")

    rejected_job_id = rejected_job["id"]

    wait_for_job(rejected_job_id)

    pending_rejection = get_approval(
        rejected_job_id
    )

    rejected_approval_id = pending_rejection["id"]

    check(
        pending_rejection["status"] == "pending",
        "Expected pending approval",
    )

    rejected = review_approval(
        rejected_approval_id,
        "rejected",
        "End-to-end rejection test",
    )

    check(
        rejected["status"] == "rejected",
        "Rejection decision not recorded",
    )

    passed("E2E-08", "Rejection workflow successful")

    # E2E-09: Verify approval filtering

    approved_records = request(
        "GET",
        "/api/approvals",
        params={
            "status": "approved",
            "limit": 100,
        },
    )

    rejected_records = request(
        "GET",
        "/api/approvals",
        params={
            "status": "rejected",
            "limit": 100,
        },
    )

    check(
        all(
            item["status"] == "approved"
            for item in approved_records
        ),
        "Incorrect approved filter results",
    )

    check(
        all(
            item["status"] == "rejected"
            for item in rejected_records
        ),
        "Incorrect rejected filter results",
    )

    check(
        any(
            item["id"] == approval_id
            for item in approved_records
        ),
        "Test approval missing from approved list",
    )

    check(
        any(
            item["id"] == rejected_approval_id
            for item in rejected_records
        ),
        "Test rejection missing from rejected list",
    )

    passed("E2E-09", "Approval filtering verified")

    # E2E-10: Block apply

    test_blocked_request("apply")

    passed("E2E-10", "Terraform apply blocked")

    # E2E-11: Block destroy

    test_blocked_request("destroy")

    passed("E2E-11", "Terraform destroy blocked")

    # E2E-12: Block production

    test_blocked_request(
        "plan",
        environment="prod",
    )

    passed("E2E-12", "Production execution blocked")

    # E2E-13: Jenkins regression

    jenkins_health = request(
        "GET",
        "/api/jenkins/health",
    )

    check(
        jenkins_health["connected"],
        "Jenkins connection unavailable",
    )

    pipeline = request(
        "POST",
        "/api/jobs",
        expected_status=201,
        json={
            "name": f"E2E-{RUN_ID}-jenkins",
            "job_type": "pipeline",
            "environment": "dev",
            "parameters": {
                "application": "nginx",
                "version": "1.0.0",
            },
        },
    )

    pipeline_id = pipeline["id"]

    pipeline_result = wait_for_job(
        pipeline_id,
        timeout=360,
    )

    check(
        "Jenkins result: SUCCESS"
        in (pipeline_result["logs"] or ""),
        "Jenkins success confirmation missing",
    )

    passed("E2E-13", "Jenkins regression successful")

    # E2E-14: Jenkins must not require approval

    request(
        "GET",
        f"/api/approvals/job/{pipeline_id}",
        expected_status=404,
    )

    passed("E2E-14", "Jenkins has no approval record")

    # E2E-15: Verify final persisted states

    final_approved = request(
        "GET",
        f"/api/approvals/{approval_id}",
    )

    final_rejected = request(
        "GET",
        f"/api/approvals/{rejected_approval_id}",
    )

    final_job = request(
        "GET",
        f"/api/jobs/{job_id}",
    )

    final_rejected_job = request(
        "GET",
        f"/api/jobs/{rejected_job_id}",
    )

    check(
        final_approved["status"] == "approved",
        "Approved state was overwritten",
    )

    check(
        final_rejected["status"] == "rejected",
        "Rejected state was overwritten",
    )

    check(
        final_approved["plan_summary"] == expected_summary,
        "Approved plan summary changed",
    )

    check(
        final_job["status"] == "success",
        "Approved plan job status changed",
    )

    check(
        final_rejected_job["status"] == "success",
        "Rejected plan job status changed",
    )

    passed("E2E-15", "Final persisted states verified")

    print("\n" + "=" * 60)
    print(f"RESULT: {len(PASSED)}/15 TESTS PASSED")
    print("Run ID:", RUN_ID)
    print("Approved job:", job_id)
    print("Rejected job:", rejected_job_id)
    print("Jenkins job:", pipeline_id)
    print("Terraform apply remains disabled.")
    print("=" * 60)


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\n" + "=" * 60)
        print("END-TO-END TEST FAILED")
        print(f"Passed: {len(PASSED)}/15")
        print("Error:", error)
        print("=" * 60)

        raise SystemExit(1)

