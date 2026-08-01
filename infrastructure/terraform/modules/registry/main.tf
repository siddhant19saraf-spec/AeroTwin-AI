locals {
  name_prefix = "${var.environment}-aerotwin"
}

# Docker Artifact Registry repository for application images
resource "google_artifact_registry_repository" "app" {
  location      = var.region
  project       = var.project_id
  repository_id = "aerotwin"
  description   = "AeroTwin ${var.environment} container images (api, worker, frontend)"
  format        = "DOCKER"
  mode          = "STANDARD_REPOSITORY"

  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Image pull access for workload service accounts
resource "google_artifact_registry_repository_iam_member" "readers" {
  for_each = toset(var.reader_service_accounts)

  project    = google_artifact_registry_repository.app.project
  location   = google_artifact_registry_repository.app.location
  repository = google_artifact_registry_repository.app.name
  role       = "roles/artifactregistry.reader"
  member     = each.value
}

# Image push access for CI/CD deploy service account
resource "google_artifact_registry_repository_iam_member" "writers" {
  for_each = toset(var.writer_service_accounts)

  project    = google_artifact_registry_repository.app.project
  location   = google_artifact_registry_repository.app.location
  repository = google_artifact_registry_repository.app.name
  role       = "roles/artifactregistry.writer"
  member     = each.value
}

# Vulnerability scanning (automatically enabled by Artifact Registry)
# Scans run on push; findings are visible in the GCP Console.
