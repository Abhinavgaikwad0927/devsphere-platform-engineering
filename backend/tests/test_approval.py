
import unittest

from pydantic import ValidationError

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.job import Job
from app.models.approval import Approval

from app.schemas.approval import (
    ApprovalDecision,
    PlanSummary,
)

from app.services.approval_service import (
    create_approval,
    get_approval,
    get_approvals,
    get_approval_by_job,
    review_approval,
    ApprovalConflictError,
    ApprovalPermissionError,
    ApprovalNotFoundError,
)


class TestApprovalService(unittest.TestCase):

    def setUp(self):

        self.engine = create_engine(
            "sqlite:///:memory:"
        )

        Base.metadata.create_all(self.engine)

        self.Session = sessionmaker(
            bind=self.engine
        )

        self.db = self.Session()

        self.job = Job(
            name="Terraform Approval Test",
            job_type="terraform",
            environment="dev",
            status="success",
            parameters={
                "action": "plan",
                "template": "local-sandbox",
            },
        )

        self.db.add(self.job)
        self.db.commit()
        self.db.refresh(self.job)

        self.summary = PlanSummary(
            resources_to_add=1,
            resources_to_change=0,
            resources_to_destroy=0,
        )

    def tearDown(self):

        self.db.close()

        self.engine.dispose()

    def create_test_approval(self):

        return create_approval(
            db=self.db,
            job_id=self.job.id,
            requested_by="demo-developer",
            plan_summary=self.summary,
        )

    def test_create_approval(self):

        approval = self.create_test_approval()

        self.assertEqual(
            approval.status,
            "pending",
        )

        self.assertEqual(
            approval.job_id,
            self.job.id,
        )

    def test_approve_request(self):

        approval = self.create_test_approval()

        result = review_approval(
            db=self.db,
            approval_id=approval.id,
            reviewed_by="demo-reviewer",
            decision=ApprovalDecision(
                decision="approved",
                comments="Plan reviewed",
            ),
        )

        self.assertEqual(
            result.status,
            "approved",
        )

        self.assertIsNotNone(
            result.reviewed_at
        )

    def test_reject_request(self):

        approval = self.create_test_approval()

        result = review_approval(
            db=self.db,
            approval_id=approval.id,
            reviewed_by="demo-reviewer",
            decision=ApprovalDecision(
                decision="rejected",
                comments="Configuration needs changes",
            ),
        )

        self.assertEqual(
            result.status,
            "rejected",
        )

    def test_duplicate_approval(self):

        self.create_test_approval()

        with self.assertRaises(
            ApprovalConflictError
        ):

            self.create_test_approval()

    def test_self_approval(self):

        approval = self.create_test_approval()

        with self.assertRaises(
            ApprovalPermissionError
        ):

            review_approval(
                db=self.db,
                approval_id=approval.id,
                reviewed_by="demo-developer",
                decision=ApprovalDecision(
                    decision="approved",
                ),
            )

    def test_review_twice(self):

        approval = self.create_test_approval()

        review_approval(
            db=self.db,
            approval_id=approval.id,
            reviewed_by="demo-reviewer",
            decision=ApprovalDecision(
                decision="approved",
            ),
        )

        with self.assertRaises(
            ApprovalConflictError
        ):

            review_approval(
                db=self.db,
                approval_id=approval.id,
                reviewed_by="another-reviewer",
                decision=ApprovalDecision(
                    decision="rejected",
                    comments="Second review",
                ),
            )

    def test_rejection_without_reason(self):

        with self.assertRaises(
            ValidationError
        ):

            ApprovalDecision(
                decision="rejected"
            )

    def test_failed_job_approval(self):

        self.job.status = "failed"

        self.db.commit()

        with self.assertRaises(
            ApprovalConflictError
        ):

            self.create_test_approval()

    def test_pipeline_job_approval(self):

        self.job.job_type = "pipeline"

        self.db.commit()

        with self.assertRaises(
            ApprovalConflictError
        ):

            self.create_test_approval()

    def test_approval_not_found(self):

        with self.assertRaises(
            ApprovalNotFoundError
        ):

            get_approval(
                self.db,
                "invalid-id",
            )

    def test_list_approvals(self):

        self.create_test_approval()

        approvals = get_approvals(
            self.db,
            status="pending",
        )

        self.assertEqual(
            len(approvals),
            1,
        )

    def test_get_approval_by_job(self):

        approval = self.create_test_approval()

        result = get_approval_by_job(
            self.db,
            self.job.id,
        )

        self.assertEqual(
            result.id,
            approval.id,
        )


if __name__ == "__main__":
    unittest.main()

