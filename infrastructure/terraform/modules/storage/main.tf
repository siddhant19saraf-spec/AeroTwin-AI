locals {
  name_prefix = "${var.environment}-aerotwin"
}

# Bucket for model artifacts (ONNX weights, model files)
resource "google_storage_bucket" "models" {
  name                        = "${local.name_prefix}-models"
  project                     = var.project_id
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  versioning {
    enabled = true
  }
  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 90 }
  }
  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Bucket for inspection images and drone footage
resource "google_storage_bucket" "media" {
  name                        = "${local.name_prefix}-media"
  project                     = var.project_id
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  versioning {
    enabled = true
  }
  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 365 }
  }
  lifecycle_rule {
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
    condition { age = 90 }
  }
  cors {
    origin          = ["https://app.aerotwin.ai", "https://*.aerotwin.ai"]
    method          = ["GET", "HEAD", "PUT", "POST"]
    response_header = ["*"]
    max_age_seconds = 3600
  }
  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Bucket for reports (PDF export)
resource "google_storage_bucket" "reports" {
  name                        = "${local.name_prefix}-reports"
  project                     = var.project_id
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  versioning {
    enabled = true
  }
  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 365 }
  }
  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
}

# Bucket for Terraform state (prod only)
resource "google_storage_bucket" "terraform_state" {
  name                        = "aerotwin-terraform-state"
  project                     = var.project_id
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  versioning {
    enabled = true
  }

  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 365 }
  }
}

# Cloud CDN backend bucket for inspection media (images, footage, report thumbnails).
# Wire this backend into the global external load balancer for the CDN-enabled
# media host (e.g. media.aerotwin.ai). Signed URLs/signed cookies protect private
# objects; public objects are cached at the edge.
resource "google_compute_backend_bucket" "media_cdn" {
  name        = "${local.name_prefix}-media-cdn"
  project     = var.project_id
  description = "Cloud CDN backend for AeroTwin inspection media"
  bucket_name = google_storage_bucket.media.name
  enable_cdn  = true

  cdn_policy {
    cache_mode                   = "CACHE_ALL_STATIC"
    default_ttl                  = 3600
    max_ttl                      = 86400
    client_ttl                   = 3600
    negative_caching             = true
    serve_while_stale            = 86400
    signed_url_cache_max_age_sec = 600
  }

  edge_security_policy = var.edge_security_policy_id

  depends_on = [google_storage_bucket.media]
}

output "bucket_names" {
  value = {
    models  = google_storage_bucket.models.name
    media   = google_storage_bucket.media.name
    reports = google_storage_bucket.reports.name
  }
}

output "media_cdn_backend" {
  value = google_compute_backend_bucket.media_cdn.name
}
