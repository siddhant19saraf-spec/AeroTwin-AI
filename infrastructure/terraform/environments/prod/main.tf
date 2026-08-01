module "aerotwin" {
  source                    = "../../"
  project_id                = "aerotwin-prod"
  region                    = "us-central1"
  environment               = "prod"
  subnet_cidr               = "10.0.0.0/20"
  db_tier                   = "db-custom-4-15360"
  redis_tier                = "REDIS_STANDARD_5GB"
  min_api_instances         = 3
  max_api_instances         = 20
  enable_gke                = true
  alert_notification_emails = ["ops@aerotwin.ai", "oncall@aerotwin.ai"]
}

output "cloud_run_api_url" { value = module.aerotwin.cloud_run_api_url }
output "cloud_sql_connection" { value = module.aerotwin.cloud_sql_connection_name }
output "kubeconfig_command" { value = module.aerotwin.kubeconfig_command }
