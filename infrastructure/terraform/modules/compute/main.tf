locals {
  name_prefix  = "${var.environment}-aerotwin"
  api_image    = "${var.region}-docker.pkg.dev/${var.project_id}/aerotwin/api"
  worker_image = "${var.region}-docker.pkg.dev/${var.project_id}/aerotwin/worker"
}

# Cloud Run API
resource "google_cloud_run_service" "api" {
  name     = "${local.name_prefix}-api"
  project  = var.project_id
  location = var.region

  template {
    spec {
      service_account_name  = var.api_service_account
      container_concurrency = 80
      timeout_seconds       = 300

      containers {
        image = local.api_image

        ports {
          container_port = 8000
          name           = "http"
        }

        env {
          name  = "ENVIRONMENT"
          value = var.environment
        }
        env {
          name = "DATABASE_URL"
          value_from {
            secret_key_ref {
              name = "aerotwin-db-url"
              key  = "latest"
            }
          }
        }
        env {
          name  = "REDIS_URL"
          value = "redis://${var.redis_host}:${var.redis_port}"
        }
        env {
          name  = "GOOGLE_CLOUD_PROJECT"
          value = var.project_id
        }

        resources {
          limits = {
            cpu    = "2000m"
            memory = "2Gi"
          }
          requests = {
            cpu    = "500m"
            memory = "512Mi"
          }
        }

        startup_probe {
          http_get {
            path = "/api/v1/health/live"
            port = 8000
          }
          initial_delay_seconds = 10
          period_seconds        = 5
          failure_threshold     = 20
          timeout_seconds       = 5
        }

        liveness_probe {
          http_get {
            path = "/api/v1/health/live"
            port = 8000
          }
          initial_delay_seconds = 30
          period_seconds        = 30
          timeout_seconds       = 5
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale"        = var.max_api_instances
        "autoscaling.knative.dev/minScale"        = var.min_api_instances
        "run.googleapis.com/vpc-access-connector" = google_vpc_access_connector.connector.id
        "run.googleapis.com/vpc-access-egress"    = "private-ranges-only"
        "run.googleapis.com/ingress"              = "all"
        "run.googleapis.com/ingress-status"       = "all"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }

  depends_on = [google_vpc_access_connector.connector]
}

# Cloud Run Worker
resource "google_cloud_run_service" "worker" {
  name     = "${local.name_prefix}-worker"
  project  = var.project_id
  location = var.region

  template {
    spec {
      service_account_name  = var.worker_service_account
      container_concurrency = 1
      timeout_seconds       = 3600

      containers {
        image = local.worker_image

        env {
          name  = "ENVIRONMENT"
          value = var.environment
        }
        env {
          name = "DATABASE_URL"
          value_from {
            secret_key_ref {
              name = "aerotwin-db-url"
              key  = "latest"
            }
          }
        }
        env {
          name  = "REDIS_URL"
          value = "redis://${var.redis_host}:${var.redis_port}"
        }

        resources {
          limits = {
            cpu    = "4000m"
            memory = "4Gi"
          }
          requests = {
            cpu    = "1000m"
            memory = "1Gi"
          }
        }
      }
    }

    metadata {
      annotations = {
        "autoscaling.knative.dev/maxScale"         = "10"
        "autoscaling.knative.dev/minScale"         = "1"
        "run.googleapis.com/vpc-access-connector"  = google_vpc_access_connector.connector.id
        "run.googleapis.com/vpc-access-egress"     = "private-ranges-only"
        "run.googleapis.com/execution-environment" = "gen2"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

# VPC Access Connector (Serverless VPC)
resource "google_vpc_access_connector" "connector" {
  name          = "${local.name_prefix}-vpc-connector"
  project       = var.project_id
  region        = var.region
  network       = split("/", var.vpc_id)[length(split("/", var.vpc_id)) - 1]
  ip_cidr_range = "10.8.0.0/28"
  machine_type  = "e2-micro"
  min_instances = 2
  max_instances = 10
}

# Optional GKE cluster
resource "google_container_cluster" "primary" {
  count      = var.enable_gke ? 1 : 0
  name       = "${local.name_prefix}-gke"
  project    = var.project_id
  location   = var.region
  network    = var.vpc_id
  subnetwork = var.private_subnet

  remove_default_node_pool = true
  initial_node_count       = 1

  networking_mode = "VPC_NATIVE"
  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = "172.16.0.0/28"
  }
  ip_allocation_policy {
    cluster_secondary_range_name  = null
    services_secondary_range_name = null
  }
  master_authorized_networks_config {
    cidr_blocks {
      cidr_block   = "10.0.0.0/20"
      display_name = "VPC"
    }
  }
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }
  release_channel {
    channel = "REGULAR"
  }
  monitoring_config {
    managed_prometheus {
      enabled = true
    }
  }
  cluster_autoscaling {
    enabled = true
    resource_limits {
      resource_type = "cpu"
      minimum       = 1
      maximum       = 32
    }
    resource_limits {
      resource_type = "memory"
      minimum       = 2
      maximum       = 128
    }
  }
}

resource "google_container_node_pool" "primary_nodes" {
  count      = var.enable_gke ? 1 : 0
  name       = "${local.name_prefix}-nodes"
  project    = var.project_id
  cluster    = google_container_cluster.primary[0].name
  location   = var.region
  node_count = 3

  autoscaling {
    min_node_count = 3
    max_node_count = 10
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }

  node_config {
    machine_type = "e2-standard-4"
    disk_size_gb = 100
    disk_type    = "pd-standard"
    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform",
    ]
    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    labels = {
      environment = var.environment
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
}

output "cloud_run_api_url" {
  value = google_cloud_run_service.api.status[0].url
}

output "kubeconfig_command" {
  value = var.enable_gke ? "gcloud container clusters get-credentials ${local.name_prefix}-gke --region ${var.region} --project ${var.project_id}" : null
}
