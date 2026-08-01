variable "project_id" { type = string }
variable "environment" { type = string }
variable "region" { type = string }

variable "edge_security_policy_id" {
  description = "Optional Cloud Armor edge security policy to attach to the CDN backend bucket"
  type        = string
  default     = null
}
