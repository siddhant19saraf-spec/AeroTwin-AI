variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "environment" {
  description = "Deployment environment (dev/staging/prod)"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
}

variable "reader_service_accounts" {
  description = "Service account emails with image pull access"
  type        = list(string)
  default     = []
}

variable "writer_service_accounts" {
  description = "Service account emails with image push access (CI/CD)"
  type        = list(string)
  default     = []
}
