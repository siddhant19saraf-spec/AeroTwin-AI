variable "project_id" { type = string }
variable "region" { type = string }
variable "environment" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet" {
  type    = string
  default = null
}
variable "db_tier" {
  type    = string
  default = "db-custom-2-7680"
}
variable "db_version" {
  type    = string
  default = "POSTGRES_15"
}
variable "redis_tier" {
  type    = string
  default = "REDIS_STANDARD_SMALL"
}
variable "db_name" {
  type    = string
  default = "aerotwin"
}
variable "db_user" {
  type    = string
  default = "aerotwin"
}
