variable "aws_region" { type = string, default = "ap-south-1" }
variable "cluster_name" { type = string, default = "ensp461-hospital" }
variable "vpc_cidr" { type = string, default = "10.50.0.0/16" }
variable "private_subnets" { type = list(string), default = ["10.50.1.0/24", "10.50.2.0/24"] }
variable "public_subnets" { type = list(string), default = ["10.50.101.0/24", "10.50.102.0/24"] }
