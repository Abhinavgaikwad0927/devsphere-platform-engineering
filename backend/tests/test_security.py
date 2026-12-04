
import unittest

from pydantic import ValidationError

from app.schemas.job import JobCreate

from app.schemas.approval import (
    ApprovalDecision,
    PlanSummary,
)


class TestSecurityValidation(unittest.TestCase):

    def terraform_request(self, **overrides):

        payload = {
            "name": "Security validation test",
            "job_type": "terraform",
            "environment": "dev",
            "parameters": {
                "action": "plan",
                "template": "local-sandbox",
            },
        }

        payload.update(overrides)

        return JobCreate(**payload)

    def test_valid_terraform_request(self):

        job = self.terraform_request()

        self.assertEqual(
            job.parameters["action"],
            "plan",
        )

    def test_apply_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "apply"
                }
            )

    def test_destroy_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "destroy"
                }
            )

    def test_unknown_action_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "unsupported"
                }
            )

    def test_production_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                environment="prod"
            )

    def test_qa_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                environment="qa"
            )

    def test_unknown_template_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "plan",
                    "template": "unknown",
                }
            )

    def test_custom_command_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "plan",
                    "command": "unsupported",
                }
            )

    def test_custom_working_directory_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                parameters={
                    "action": "plan",
                    "working_directory": "/tmp",
                }
            )

    def test_client_status_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                status="success"
            )

    def test_client_identity_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                requested_by="another-user"
            )

    def test_blank_job_name_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                name="   "
            )

    def test_long_job_name_blocked(self):

        with self.assertRaises(ValidationError):

            self.terraform_request(
                name="x" * 201
            )

    def test_invalid_approval_decision(self):

        with self.assertRaises(ValidationError):

            ApprovalDecision(
                decision="pending"
            )

    def test_reviewer_override_blocked(self):

        with self.assertRaises(ValidationError):

            ApprovalDecision(
                decision="approved",
                reviewed_by="another-user",
            )

    def test_approval_status_override_blocked(self):

        with self.assertRaises(ValidationError):

            ApprovalDecision(
                decision="approved",
                status="pending",
            )

    def test_blank_rejection_reason(self):

        with self.assertRaises(ValidationError):

            ApprovalDecision(
                decision="rejected",
                comments="   ",
            )

    def test_long_review_comments(self):

        with self.assertRaises(ValidationError):

            ApprovalDecision(
                decision="approved",
                comments="x" * 2001,
            )

    def test_negative_resource_count(self):

        with self.assertRaises(ValidationError):

            PlanSummary(
                resources_to_add=-1,
                resources_to_change=0,
                resources_to_destroy=0,
            )

    def test_string_resource_count(self):

        with self.assertRaises(ValidationError):

            PlanSummary(
                resources_to_add="1",
                resources_to_change=0,
                resources_to_destroy=0,
            )

    def test_boolean_resource_count(self):

        with self.assertRaises(ValidationError):

            PlanSummary(
                resources_to_add=True,
                resources_to_change=0,
                resources_to_destroy=0,
            )

    def test_valid_approval_decision(self):

        decision = ApprovalDecision(
            decision="approved",
            comments="Plan reviewed",
        )

        self.assertEqual(
            decision.decision,
            "approved",
        )


if __name__ == "__main__":
    unittest.main()

