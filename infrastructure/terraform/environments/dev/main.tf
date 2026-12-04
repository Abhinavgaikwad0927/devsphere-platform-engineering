
module "vpc" {
  source = "git::https://github.com/Abhinavgaikwad0927/terraform-infra.git//modules/vpc?ref=v1.0.0"

  project_name = var.project_name
  environment  = var.environment

  vpc_cidr       = var.vpc_cidr
  public_subnet1 = var.public_subnet1
  public_subnet2 = var.public_subnet2

  az1 = var.az1
  az2 = var.az2

  assign_public_ip = false
}

module "security_group" {
  source = "git::https://github.com/Abhinavgaikwad0927/terraform-infra.git//modules/security-group?ref=v1.0.0"

  vpc_id              = module.vpc.vpc_id
  security_group_name = "${var.project_name}-${var.environment}-sg"
  environment         = var.environment

  description = "DevSphere development security group"

  ingress_rules = []
  egress_rules  = []
}

