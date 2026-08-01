variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet" { type = string }
variable "database_connection_name" { type = string }
variable "redis_host" { type = string }
variable "redis_port" { type = string }
variable "api_service_account" { type = string }
variable "worker_service_account" { type = string }
variable "enable_gke" {
  type    = bool
  default = false
}
variable "min_api_instances" {
  type    = number
  default = 2
}
variable "max_api_instances" {
  type    = number
  default = 20
}
