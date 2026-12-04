
output "vpc_id" {
  value = module.vpc.vpc_id
}

output "public_subnet_ids" {
  value = module.vpc.public_subnet_ids
}

output "security_group_id" {
  value = module.security_group.sg_id
}

output "internet_gateway_id" {
  value = module.vpc.internet_gateway_id
}

