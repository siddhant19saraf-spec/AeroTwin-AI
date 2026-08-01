variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "vpc_name" { type = string }
variable "subnet_name" { type = string }
variable "subnet_cidr" { type = string }
variable "enable_private_access" {
  type    = bool
  default = true
}
