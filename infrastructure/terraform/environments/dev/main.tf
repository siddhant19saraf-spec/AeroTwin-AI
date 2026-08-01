module "aerotwin" {
  source                    = "../../"
  project_id                = "aerotwin-dev"
  region                    = "us-central1"
  environment               = "dev"
  subnet_cidr               = "10.0.1.0/24"
  db_tier                   = "db-custom-1-3840"
  redis_tier                = "REDIS_STANDARD_SMALL"
  min_api_instances         = 1
  max_api_instances         = 5
  alert_notification_emails = ["devops@aerotwin.ai"]
}

output "cloud_run_api_url" { value = module.aerotwin.cloud_run_api_url }
output "cloud_sql_connection" { value = module.aerotwin.cloud_sql_connection_name }
