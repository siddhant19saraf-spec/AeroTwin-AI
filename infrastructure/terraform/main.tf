terraform {
  required_version = ">= 1.6"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.30"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.30"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
  backend "gcs" {
    bucket = "aerotwin-terraform-state"
    prefix = "terraform/state"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

data "google_project" "project" {}

# Networking
module "networking" {
  source                = "./modules/networking"
  project_id            = var.project_id
  region                = var.region
  environment           = var.environment
  vpc_name              = "${var.environment}-aerotwin-vpc"
  subnet_name           = "${var.environment}-aerotwin-subnet"
  subnet_cidr           = var.subnet_cidr
  enable_private_access = true
}

# Database (Cloud SQL + Memorystore)
module "database" {
  source         = "./modules/database"
  project_id     = var.project_id
  region         = var.region
  environment    = var.environment
  vpc_id         = module.networking.vpc_id
  private_subnet = module.networking.private_subnet
  db_tier        = var.db_tier
  db_version     = "POSTGRES_15"
  redis_tier     = var.redis_tier
  db_name        = var.db_name
  db_user        = var.db_user
}

# Storage (GCS)
module "storage" {
  source      = "./modules/storage"
  project_id  = var.project_id
  environment = var.environment
  region      = var.region
}

# IAM
module "iam" {
  source             = "./modules/iam"
  project_id         = var.project_id
  environment        = var.environment
  cloud_run_services = ["api", "worker", "migrate"]
}

# Container registry (Artifact Registry)
module "registry" {
  source      = "./modules/registry"
  project_id  = var.project_id
  region      = var.region
  environment = var.environment
  reader_service_accounts = [
    module.iam.api_service_account,
    module.iam.worker_service_account,
  ]
  writer_service_accounts = var.deploy_service_accounts
}

# Secret Manager
module "secrets" {
  source      = "./modules/secrets"
  project_id  = var.project_id
  environment = var.environment
  secret_values = {
    secret_key = var.app_secret_key
  }
  placeholder_secrets = [
    "aerotwin-db-url",
    "aerotwin-redis-url",
  ]
  reader_secret = "secret_key"
  accessor_service_accounts = [
    module.iam.api_service_account,
    module.iam.worker_service_account,
  ]
}

# Compute (Cloud Run)
module "compute" {
  source                   = "./modules/compute"
  project_id               = var.project_id
  region                   = var.region
  environment              = var.environment
  vpc_id                   = module.networking.vpc_id
  private_subnet           = module.networking.private_subnet
  database_connection_name = module.database.connection_name
  redis_host               = module.database.redis_host
  redis_port               = module.database.redis_port
  api_service_account      = module.iam.api_service_account
  worker_service_account   = module.iam.worker_service_account
  enable_gke               = var.enable_gke
  min_api_instances        = var.min_api_instances
  max_api_instances        = var.max_api_instances
  depends_on               = [module.networking, module.database, module.storage, module.iam]
}

# Monitoring
module "monitoring" {
  source              = "./modules/monitoring"
  project_id          = var.project_id
  environment         = var.environment
  notification_emails = var.alert_notification_emails
}
