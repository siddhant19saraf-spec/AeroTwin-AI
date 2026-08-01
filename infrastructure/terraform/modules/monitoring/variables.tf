variable "project_id" { type = string }
variable "environment" { type = string }
variable "notification_emails" {
  type    = list(string)
  default = ["ops@aerotwin.ai"]
}
