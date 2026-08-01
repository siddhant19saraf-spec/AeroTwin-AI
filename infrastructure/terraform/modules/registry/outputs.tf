output "repository_id" {
  description = "Fully qualified Artifact Registry repository ID"
  value       = google_artifact_registry_repository.app.id
}

output "repository_url" {
  description = "Docker image URL prefix (region-docker.pkg.dev/project/aerotwin)"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/aerotwin"
}
