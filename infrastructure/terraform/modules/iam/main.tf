locals {
  name_prefix = "${var.environment}-aerotwin"
}

# API service account (Cloud Run → Cloud SQL, GCS, Redis)
resource "google_service_account" "api" {
  account_id   = "${local.name_prefix}-api"
  display_name = "AeroTwin ${var.environment} API Service Account"
  project      = var.project_id
}

resource "google_project_iam_member" "api_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.api.email}"
}

resource "google_project_iam_member" "api_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.api.email}"
}

# Worker service account
resource "google_service_account" "worker" {
  account_id   = "${local.name_prefix}-worker"
  display_name = "AeroTwin ${var.environment} Worker Service Account"
  project      = var.project_id
}

resource "google_project_iam_member" "worker_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_project_iam_member" "worker_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_project_iam_member" "worker_storage_object_admin" {
  project = var.project_id
  role    = "roles/storage.objectAdmin"
  member  = "serviceAccount:${google_service_account.worker.email}"
}

# Database proxy service account
resource "google_service_account" "db_proxy" {
  account_id   = "${local.name_prefix}-db-proxy"
  display_name = "AeroTwin ${var.environment} Cloud SQL Proxy Service Account"
  project      = var.project_id
}

resource "google_project_iam_member" "db_proxy_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.db_proxy.email}"
}

# Terraform service account (prod only)
resource "google_service_account" "terraform" {
  count        = var.environment == "prod" ? 1 : 0
  account_id   = "aerotwin-terraform"
  display_name = "AeroTwin Terraform Service Account"
  project      = var.project_id
}

resource "google_project_iam_member" "terraform_roles" {
  for_each = var.environment == "prod" ? toset([
    "roles/editor",
    "roles/iam.securityAdmin",
    "roles/secretmanager.admin",
  ]) : toset([])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.terraform[0].email}"
}

output "api_service_account" {
  value = google_service_account.api.email
}

output "worker_service_account" {
  value = google_service_account.worker.email
}

output "service_account_emails" {
  value = {
    api       = google_service_account.api.email
    worker    = google_service_account.worker.email
    db_proxy  = google_service_account.db_proxy.email
    terraform = var.environment == "prod" ? google_service_account.terraform[0].email : null
  }
}
