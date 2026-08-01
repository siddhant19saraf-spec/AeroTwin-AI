variable "project_id" { type = string }
variable "environment" { type = string }
variable "cloud_run_services" {
  type    = list(string)
  default = ["api", "worker", "frontend"]
}
