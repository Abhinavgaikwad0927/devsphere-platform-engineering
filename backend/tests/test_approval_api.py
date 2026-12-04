
import unittest

from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db

from app.models.job import Job
from app.models.approval import Approval

from app.schemas.approval import PlanSummary

from app.services.approval_service import (
    create_approval,
)

from app.api.routes.approvals import (
    get_current_reviewer,
)


class TestApprovalAPI(unittest.TestCase):

    def setUp(self):

        self.engine = create_engine(
            "sqlite://",
            connect_args={
                "check_same_thread": False
            },
            poolclass=StaticPool,
        )

        Base.metadata.create_all(self.engine)

        self.Session = sessionmaker(
            bind=self.engine
        )

        def override_get_db():

            db = self.Session()

            try:
                yield db

            finally:
                db.close()

        app.dependency_overrides[get_db] = (
            override_get_db
        )

        app.dependency_overrides[
            get_current_reviewer
        ] = lambda: "demo-reviewer"

        self.client = TestClient(app)

        with self.Session() as db:

            job = Job(
                name="Terraform API Test",
                job_type="terraform",
                environment="dev",
                status="success",
                parameters={
                    "action": "plan",
                    "template": "local-sandbox",
                },
            )

            db.add(job)
            db.commit()
            db.refresh(job)

            self.job_id = job.id

            approval = create_approval(
                db=db,
                job_id=job.id,
                requested_by="demo-developer",
                plan_summary=PlanSummary(
                    resources_to_add=1,
                    resources_to_change=0,
                    resources_to_destroy=0,
                ),
            )

            self.approval_id = approval.id

    def tearDown(self):

        self.client.close()

        app.dependency_overrides.clear()

        self.engine.dispose()

    def test_list_approvals(self):

        response = self.client.get(
            "/api/approvals"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

    def test_filter_approvals(self):

        response = self.client.get(
            "/api/approvals?status=pending"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

        response = self.client.get(
            "/api/approvals?status=approved"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 0)

    def test_get_approval(self):

        response = self.client.get(
            f"/api/approvals/{self.approval_id}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "pending",
        )

    def test_get_approval_by_job(self):

        response = self.client.get(
            f"/api/approvals/job/{self.job_id}"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["job_id"],
            self.job_id,
        )

    def test_approve_request(self):

        response = self.client.post(
            f"/api/approvals/{self.approval_id}/review",
            json={
                "decision": "approved",
                "comments": "Plan reviewed",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "approved",
        )

        self.assertEqual(
            response.json()["reviewed_by"],
            "demo-reviewer",
        )

    def test_reject_request(self):

        response = self.client.post(
            f"/api/approvals/{self.approval_id}/review",
            json={
                "decision": "rejected",
                "comments": "Configuration needs changes",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["status"],
            "rejected",
        )

    def test_duplicate_review(self):

        endpoint = (
            f"/api/approvals/{self.approval_id}/review"
        )

        first = self.client.post(
            endpoint,
            json={"decision": "approved"},
        )

        self.assertEqual(first.status_code, 200)

        second = self.client.post(
            endpoint,
            json={
                "decision": "rejected",
                "comments": "Second review",
            },
        )

        self.assertEqual(second.status_code, 409)

    def test_self_approval(self):

        app.dependency_overrides[
            get_current_reviewer
        ] = lambda: "demo-developer"

        response = self.client.post(
            f"/api/approvals/{self.approval_id}/review",
            json={"decision": "approved"},
        )

        self.assertEqual(response.status_code, 403)

    def test_rejection_without_reason(self):

        response = self.client.post(
            f"/api/approvals/{self.approval_id}/review",
            json={"decision": "rejected"},
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_decision(self):

        response = self.client.post(
            f"/api/approvals/{self.approval_id}/review",
            json={"decision": "invalid"},
        )

        self.assertEqual(response.status_code, 422)

    def test_approval_not_found(self):

        response = self.client.get(
            "/api/approvals/invalid-id"
        )

        self.assertEqual(response.status_code, 404)

    def test_job_approval_not_found(self):

        response = self.client.get(
            "/api/approvals/job/invalid-id"
        )

        self.assertEqual(response.status_code, 404)

    def test_invalid_status_filter(self):

        response = self.client.get(
            "/api/approvals?status=invalid"
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_pagination(self):

        response = self.client.get(
            "/api/approvals?limit=101"
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()

