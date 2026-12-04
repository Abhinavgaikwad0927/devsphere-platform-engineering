
import unittest

from app.services.terraform import TerraformService


class TestTerraformService(unittest.TestCase):

    def setUp(self):
        self.service = TerraformService()

    def test_terraform_version(self):

        result = self.service.get_version()

        self.assertTrue(result["success"])
        self.assertEqual(result["return_code"], 0)

    def test_terraform_plan(self):

        result = self.service.generate_plan("dev")

        self.assertTrue(result["success"])
        self.assertEqual(len(result["logs"]), 3)

        for step in result["logs"]:
            self.assertTrue(step["success"])

    def test_invalid_environment(self):

        with self.assertRaises(ValueError):
            self.service.generate_plan("prod")


if __name__ == "__main__":
    unittest.main()

