locals {
  name_prefix = "${var.environment}-aerotwin"
}

# Uptime Check (API health)
resource "google_monitoring_uptime_check_config" "api_health" {
  display_name = "${var.environment} API Health Check"
  timeout      = "10s"
  period       = "60s"

  http_check {
    path         = "/api/v1/health/live"
    port         = 443
    use_ssl      = true
    validate_ssl = true
  }

  monitored_resource {
    type = "uptime_url"
    labels = {
      host = var.environment == "prod" ? "api.aerotwin.ai" : "${var.environment}-api.aerotwin.ai"
    }
  }
}

# Alert Policies
resource "google_monitoring_alert_policy" "api_error_rate" {
  display_name = "${var.environment} API Error Rate > 5%"
  combiner     = "OR"
  enabled      = true

  conditions {
    display_name = "Error rate > 5% for 5 minutes"
    condition_threshold {
      filter          = "metric.type=\"run.googleapis.com/request_count\" AND resource.labels.service_name=\"${local.name_prefix}-api\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.05
      aggregations {
        alignment_period     = "60s"
        per_series_aligner   = "ALIGN_RATE"
        cross_series_reducer = "REDUCE_SUM"
      }
    }
  }

  notification_channels = var.notification_emails
  alert_strategy {
    auto_close = "1800s"
  }
}

resource "google_monitoring_alert_policy" "api_latency" {
  display_name = "${var.environment} API P95 Latency > 2s"
  combiner     = "OR"
  enabled      = true

  conditions {
    display_name = "P95 latency > 2s for 5 minutes"
    condition_threshold {
      filter          = "metric.type=\"run.googleapis.com/request_latencies\" AND resource.labels.service_name=\"${local.name_prefix}-api\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 2000
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_PERCENTILE_95"
      }
    }
  }

  notification_channels = var.notification_emails
}

resource "google_monitoring_alert_policy" "service_down" {
  display_name = "${var.environment} Service Down"
  combiner     = "OR"
  enabled      = true

  conditions {
    display_name = "Uptime check failed"
    condition_threshold {
      filter          = "metric.type=\"monitoring.googleapis.com/uptime_check/check_passed\" AND resource.labels.check_id=\"${google_monitoring_uptime_check_config.api_health.uptime_check_id}\""
      duration        = "120s"
      comparison      = "COMPARISON_LT"
      threshold_value = 1
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_NEXT_OLDER"
      }
    }
  }

  notification_channels = var.notification_emails
  alert_strategy {
    auto_close = "3600s"
  }
}

resource "google_monitoring_alert_policy" "db_cpu" {
  display_name = "${var.environment} Database CPU > 80%"
  combiner     = "OR"
  enabled      = true

  conditions {
    display_name = "Cloud SQL CPU > 80% for 10 minutes"
    condition_threshold {
      filter          = "metric.type=\"cloudsql.googleapis.com/database/cpu/utilization\" AND resource.labels.database_id=\"${var.project_id}:${var.environment}-aerotwin-db\""
      duration        = "600s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }

  notification_channels = var.notification_emails
}

resource "google_monitoring_alert_policy" "disk_space" {
  display_name = "${var.environment} Database Disk Space > 85%"
  combiner     = "OR"
  enabled      = true

  conditions {
    display_name = "Disk utilization > 85%"
    condition_threshold {
      filter          = "metric.type=\"cloudsql.googleapis.com/database/disk/utilization\" AND resource.labels.database_id=\"${var.project_id}:${var.environment}-aerotwin-db\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.85
    }
  }

  notification_channels = var.notification_emails
}

# Notification Channels
resource "google_monitoring_notification_channel" "email" {
  for_each     = toset(var.notification_emails)
  display_name = "Email Notification (${each.value})"
  type         = "email"
  labels = {
    email_address = each.value
  }
}

locals {
  notification_emails = [for c in google_monitoring_notification_channel.email : c.name]
}
