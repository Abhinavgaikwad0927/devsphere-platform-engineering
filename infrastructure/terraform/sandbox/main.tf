terraform {
  required_version = ">= 1.5.0"
}

variable "project_name" {
  description = "Project name"
  type        = string
  default     = "devsphere"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "qa", "prod"], var.environment)
    error_message = "Invalid environment."
  }
}

resource "terraform_data" "infrastructure_test" {
  input = {
    project     = var.project_name
    environment = var.environment
    managed_by  = "DevSphere"
  }
}

output "infrastructure_details" {
  value = terraform_data.infrastructure_test.output
}
