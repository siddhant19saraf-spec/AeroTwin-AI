output "project_id" {
  value = var.project_id
}

output "vpc_name" {
  value = module.networking.vpc_name
}

output "cloud_run_api_url" {
  value = module.compute.cloud_run_api_url
}

output "cloud_sql_connection_name" {
  value = module.database.connection_name
}

output "redis_host" {
  value = module.database.redis_host
}

output "gcs_buckets" {
  value = module.storage.bucket_names
}

output "service_accounts" {
  value = module.iam.service_account_emails
}

output "kubeconfig_command" {
  value = var.enable_gke ? module.compute.kubeconfig_command : null
}
