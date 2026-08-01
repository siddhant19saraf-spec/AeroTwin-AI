variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Deployment environment (dev/staging/prod)"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "subnet_cidr" {
  description = "CIDR range for the VPC subnet"
  type        = string
  default     = "10.0.0.0/20"
}

variable "db_tier" {
  description = "Cloud SQL tier"
  type        = string
  default     = "db-custom-2-7680"
}

variable "redis_tier" {
  description = "Memorystore Redis tier"
  type        = string
  default     = "REDIS_STANDARD_SMALL"
}

variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "aerotwin"
}

variable "db_user" {
  description = "PostgreSQL database user"
  type        = string
  default     = "aerotwin"
}

variable "alert_notification_emails" {
  description = "Email addresses for alert notifications"
  type        = list(string)
  default     = ["ops@aerotwin.ai"]
}

variable "enable_gke" {
  description = "Deploy GKE cluster in addition to Cloud Run"
  type        = bool
  default     = false
}

variable "min_api_instances" {
  description = "Minimum Cloud Run instances for the API"
  type        = number
  default     = 2
}

variable "max_api_instances" {
  description = "Maximum Cloud Run instances for the API"
  type        = number
  default     = 20
}

variable "domain" {
  description = "Root domain for the application"
  type        = string
  default     = "aerotwin.ai"
}

variable "app_secret_key" {
  description = "Application secret key stored in Secret Manager (provide via tfvars or environment)"
  type        = string
  sensitive   = true
  default     = ""
}

variable "deploy_service_accounts" {
  description = "Service account emails with Artifact Registry push access (CI/CD)"
  type        = list(string)
  default     = []
}
