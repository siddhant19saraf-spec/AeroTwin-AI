module "aerotwin" {
  source                    = "../../"
  project_id                = "aerotwin-staging"
  region                    = "us-central1"
  environment               = "staging"
  subnet_cidr               = "10.0.2.0/24"
  db_tier                   = "db-custom-2-7680"
  redis_tier                = "REDIS_STANDARD_SMALL"
  min_api_instances         = 2
  max_api_instances         = 10
  alert_notification_emails = ["devops@aerotwin.ai"]
}

output "cloud_run_api_url" { value = module.aerotwin.cloud_run_api_url }
output "cloud_sql_connection" { value = module.aerotwin.cloud_sql_connection_name }
