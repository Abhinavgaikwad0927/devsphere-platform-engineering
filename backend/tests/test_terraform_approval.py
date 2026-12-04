
import unittest

from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base

from app.models.job import Job
from app.models.approval import Approval

from app.services.terraform import TerraformService

from app.services.approval_service import (
    get_approval_by_job,
)

from app.workers.tasks import (
    execute_terraform_job,
)


class TestTerraformApproval(unittest.TestCase):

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
            name="Terraform Approval Integration",
            job_type="terraform",
            environment="dev",
            status="running",
            parameters={
                "action": "plan",
                "template": "local-sandbox",
            },
        )

        self.db.add(self.job)
        self.db.commit()
        self.db.refresh(self.job)

    def tearDown(self):

        self.db.close()
        self.engine.dispose()

    def test_plan_summary(self):

        plan_data = {
            "resource_changes": [
                {
                    "mode": "managed",
                    "change": {
                        "actions": ["create"]
                    },
                },
                {
                    "mode": "managed",
                    "change": {
                        "actions": ["update"]
                    },
                },
                {
                    "mode": "managed",
                    "change": {
                        "actions": ["delete"]
                    },
                },
            ]
        }

        summary = TerraformService.extract_plan_summary(
            plan_data
        )

        self.assertEqual(
            summary["resources_to_add"], 1
        )

        self.assertEqual(
            summary["resources_to_change"], 1
        )

        self.assertEqual(
            summary["resources_to_destroy"], 1
        )

    def test_replacement_summary(self):

        plan_data = {
            "resource_changes": [
                {
                    "mode": "managed",
                    "change": {
                        "actions": ["delete", "create"]
                    },
                }
            ]
        }

        summary = TerraformService.extract_plan_summary(
            plan_data
        )

        self.assertEqual(
            summary["resources_to_add"], 1
        )

        self.assertEqual(
            summary["resources_to_destroy"], 1
        )

        self.assertEqual(
            summary["resources_to_change"], 0
        )

    def test_empty_plan_summary(self):

        summary = TerraformService.extract_plan_summary(
            {"resource_changes": []}
        )

        self.assertEqual(
            summary["resources_to_add"], 0
        )

        self.assertEqual(
            summary["resources_to_change"], 0
        )

        self.assertEqual(
            summary["resources_to_destroy"], 0
        )

    def test_successful_plan_creates_approval(self):

        result = execute_terraform_job(
            self.db,
            self.job,
        )

        approval = get_approval_by_job(
            self.db,
            self.job.id,
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertIsNotNone(approval)

        self.assertEqual(
            approval.status, "pending"
        )

        self.assertEqual(
            approval.plan_summary["resources_to_add"],
            1,
        )

    @patch(
        "app.workers.tasks.TerraformService"
    )
    def test_failed_plan_no_approval(
        self,
        mock_terraform,
    ):

        mock_terraform.return_value.generate_plan.return_value = {
            "success": False,
            "failed_step": "plan",
            "logs": [],
        }

        result = execute_terraform_job(
            self.db,
            self.job,
        )

        approval = get_approval_by_job(
            self.db,
            self.job.id,
        )

        self.assertEqual(
            result["status"], "failed"
        )

        self.assertIsNone(approval)

    def test_apply_not_allowed(self):

        self.job.parameters = {
            "action": "apply",
            "template": "local-sandbox",
        }

        self.db.commit()

        with self.assertRaises(ValueError):

            execute_terraform_job(
                self.db,
                self.job,
            )

    def test_invalid_environment(self):

        self.job.environment = "qa"

        self.db.commit()

        with self.assertRaises(ValueError):

            execute_terraform_job(
                self.db,
                self.job,
            )

    @patch(
        "app.workers.tasks.create_approval"
    )
    def test_approval_failure_rolls_back_success(
        self,
        mock_create_approval,
    ):

        mock_create_approval.side_effect = RuntimeError(
            "Approval creation failed"
        )

        with self.assertRaises(RuntimeError):

            execute_terraform_job(
                self.db,
                self.job,
            )

        self.db.rollback()
        self.db.refresh(self.job)

        self.assertEqual(
            self.job.status, "running"
        )

        self.assertIsNone(
            get_approval_by_job(
                self.db,
                self.job.id,
            )
        )


if __name__ == "__main__":
    unittest.main()

