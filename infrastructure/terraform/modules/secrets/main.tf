locals {
  # Core secrets created from supplied values; each gets a version.
  core_secrets = {
    for k, v in var.secret_values : k => v
  }
}

resource "google_secret_manager_secret" "core" {
  for_each = local.core_secrets

  project   = var.project_id
  secret_id = each.key
  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "core" {
  for_each = local.core_secrets

  secret      = google_secret_manager_secret.core[each.key].id
  secret_data = each.value
}

# Placeholders for secrets provisioned out-of-band (e.g. DB password generated
# by the database module or rotated by scripts). Secret Manager requires at
# least one version before it can be referenced; 'disabled' flag is documented.
resource "google_secret_manager_secret" "placeholder" {
  for_each = toset(var.placeholder_secrets)

  project   = var.project_id
  secret_id = each.key
  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
  replication {
    auto {}
  }
}

# Secret access for workload service accounts
resource "google_secret_manager_secret_iam_member" "core_readers" {
  for_each = toset(var.accessor_service_accounts)

  project   = var.project_id
  secret_id = google_secret_manager_secret.core[var.reader_secret].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = each.value

  depends_on = [google_secret_manager_secret.core]
}

# Secret access for workload service accounts (placeholder secrets)
resource "google_secret_manager_secret_iam_member" "placeholder_readers" {
  for_each = toset(var.accessor_service_accounts)

  project   = var.project_id
  secret_id = var.placeholder_secrets[0]
  role      = "roles/secretmanager.secretAccessor"
  member    = each.value
}
