variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "environment" {
  description = "Deployment environment (dev/staging/prod)"
  type        = string
}

variable "secret_values" {
  description = "Map of secret name → value to provision with an initial version"
  type        = map(string)
  default     = {}
}

variable "placeholder_secrets" {
  description = "Secret names created without a version (provisioned out-of-band, e.g. rotated DB credentials)"
  type        = list(string)
  default     = []
}

variable "reader_secret" {
  description = "Core secret to bind accessor IAM to"
  type        = string
  default     = "secret_key"
}

variable "accessor_service_accounts" {
  description = "Service account emails granted secretAccessor on provisioned secrets"
  type        = list(string)
  default     = []
}

output "secret_ids" {
  value = {
    for k, v in google_secret_manager_secret.core : k => v.id
  }
}
