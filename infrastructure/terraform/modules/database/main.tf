locals {
  name_prefix = "${var.environment}-aerotwin"
}

# Cloud SQL (PostgreSQL)
resource "google_sql_database_instance" "postgres" {
  name                = "${local.name_prefix}-db"
  project             = var.project_id
  region              = var.region
  database_version    = var.db_version
  deletion_protection = var.environment == "prod"

  settings {
    tier                  = var.db_tier
    disk_type             = "PD_SSD"
    disk_size             = 100
    disk_autoresize       = true
    disk_autoresize_limit = 500

    ip_configuration {
      ipv4_enabled    = false
      private_network = var.vpc_id
      require_ssl     = true
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      start_time                     = "03:00"
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 30
        retention_unit   = "COUNT"
      }
    }

    insights_config {
      query_insights_enabled  = true
      query_string_length     = 4500
      record_application_tags = true
      record_client_address   = true
    }

    maintenance_window {
      day          = 7
      hour         = 4
      update_track = "stable"
    }

    database_flags {
      name  = "max_connections"
      value = "200"
    }
    database_flags {
      name  = "work_mem"
      value = "32768"
    }
    database_flags {
      name  = "shared_buffers"
      value = "524288"
    }
    database_flags {
      name  = "log_min_duration_statement"
      value = "1000"
    }
    database_flags {
      name  = "pg_stat_statements.track"
      value = "ALL"
    }

    user_labels = {
      environment = var.environment
      managed_by  = "terraform"
    }
  }
}

resource "google_sql_database" "database" {
  name     = var.db_name
  project  = var.project_id
  instance = google_sql_database_instance.postgres.name
}

resource "google_sql_user" "app_user" {
  name     = var.db_user
  project  = var.project_id
  instance = google_sql_database_instance.postgres.name
  password = random_password.db_password.result
}

resource "random_password" "db_password" {
  length  = 32
  special = false
}

# Memorystore (Redis)
resource "google_redis_instance" "redis" {
  name               = "${local.name_prefix}-redis"
  project            = var.project_id
  region             = var.region
  tier               = var.redis_tier
  memory_size_gb     = var.redis_tier == "REDIS_STANDARD_SMALL" ? 1 : 5
  display_name       = "AeroTwin ${var.environment} Redis"
  connect_mode       = "PRIVATE_SERVICE_ACCESS"
  authorized_network = var.vpc_id
  redis_version      = "REDIS_7"
  replica_count      = var.environment == "prod" ? 1 : 0
  read_replicas_mode = var.environment == "prod" ? "READ_REPLICAS_ENABLED" : null

  persistence_config {
    persistence_mode    = var.environment == "prod" ? "RDB" : "DISABLED"
    rdb_snapshot_period = "TWENTY_FOUR_HOURS"
  }

  labels = {
    environment = var.environment
    managed_by  = "terraform"
  }
}

output "connection_name" {
  value     = google_sql_database_instance.postgres.connection_name
  sensitive = false
}

output "db_password" {
  value     = random_password.db_password.result
  sensitive = true
}

output "redis_host" {
  value = google_redis_instance.redis.host
}

output "redis_port" {
  value = google_redis_instance.redis.port
}
