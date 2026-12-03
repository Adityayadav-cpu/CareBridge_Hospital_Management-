provider "aws" { region = var.aws_region }
data "aws_availability_zones" "available" { state = "available" }
module "vpc" {
  source = "terraform-aws-modules/vpc/aws"
  version = "5.19.0"
  name = "${var.cluster_name}-vpc"
  cidr = var.vpc_cidr
  azs = slice(data.aws_availability_zones.available.names, 0, 2)
  private_subnets = var.private_subnets
  public_subnets = var.public_subnets
  enable_nat_gateway = true
  single_nat_gateway = true
  enable_dns_hostnames = true
  enable_dns_support = true
  public_subnet_tags = {"kubernetes.io/role/elb" = "1"}
  private_subnet_tags = {"kubernetes.io/role/internal-elb" = "1"}
}
module "eks" {
  source = "terraform-aws-modules/eks/aws"
  version = "20.37.1"
  cluster_name = var.cluster_name
  cluster_version = "1.31"
  cluster_endpoint_public_access = true
  cluster_endpoint_public_access_cidrs = ["0.0.0.0/0"] # Restrict to trusted CIDR before use.
  vpc_id = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets
  enable_irsa = true
  eks_managed_node_groups = {
    lab = { instance_types = ["t3.large"], min_size = 1, max_size = 3, desired_size = 2 }
  }
}
resource "aws_ecr_repository" "hospital" {
  name = "carebridge-hms"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
  force_delete = false
}
