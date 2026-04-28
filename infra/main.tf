terraform {
  backend "s3" {
    bucket         = "researcher-tfstate-PLACEHOLDER"
    key            = "dev/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "researcher-tfstate-lock"
    profile        = "personal"
    encrypt        = true
  }
}

data "aws_caller_identity" "current" {}

locals {
  account_id = data.aws_caller_identity.current.account_id
}

# ── Secrets Manager ───────────────────────────────────────────────────────────

resource "aws_secretsmanager_secret" "db_password" {
  name        = "${var.project}/db_password"
  description = "Aurora PostgreSQL master password"

  tags = {
    Project     = var.project
    Environment = var.env
  }
}

resource "aws_secretsmanager_secret_version" "db_password" {
  secret_id     = aws_secretsmanager_secret.db_password.id
  secret_string = var.db_master_password
}

resource "aws_secretsmanager_secret" "llm_api_key" {
  name        = "${var.project}/llm_api_key"
  description = "LLM provider API key (e.g. OpenAI)"

  tags = {
    Project     = var.project
    Environment = var.env
  }
}

resource "aws_secretsmanager_secret_version" "llm_api_key" {
  secret_id     = aws_secretsmanager_secret.llm_api_key.id
  secret_string = jsonencode({ api_key = "PLACEHOLDER_UPDATE_ME" })
}

resource "aws_secretsmanager_secret" "serper_api_key" {
  name        = "${var.project}/serper_api_key"
  description = "Serper / Brave web-search API key"

  tags = {
    Project     = var.project
    Environment = var.env
  }
}

resource "aws_secretsmanager_secret_version" "serper_api_key" {
  secret_id     = aws_secretsmanager_secret.serper_api_key.id
  secret_string = jsonencode({ api_key = "PLACEHOLDER_UPDATE_ME" })
}

# ── Modules ───────────────────────────────────────────────────────────────────

module "networking" {
  source  = "./modules/networking"
  project = var.project
  env     = var.env
}

module "auth" {
  source                = "./modules/auth"
  project               = var.project
  env                   = var.env
  cognito_callback_urls = var.cognito_callback_urls
  cognito_logout_urls   = var.cognito_logout_urls
}

module "storage" {
  source     = "./modules/storage"
  project    = var.project
  env        = var.env
  account_id = local.account_id
}

module "database" {
  source             = "./modules/database"
  project            = var.project
  env                = var.env
  private_subnet_ids = module.networking.private_subnet_ids
  db_sg_id           = module.networking.db_sg_id
  db_master_password = var.db_master_password
}

module "queues" {
  source  = "./modules/queues"
  project = var.project
  env     = var.env
}

module "compute" {
  source             = "./modules/compute"
  project            = var.project
  env                = var.env
  private_subnet_ids = module.networking.private_subnet_ids
  lambda_sg_id       = module.networking.lambda_sg_id
  db_secret_arn      = aws_secretsmanager_secret.db_password.arn
  llm_secret_arn     = aws_secretsmanager_secret.llm_api_key.arn
  serper_secret_arn  = aws_secretsmanager_secret.serper_api_key.arn
  task_queue_url     = module.queues.task_queue_url
  task_queue_arn     = module.queues.task_queue_arn
  result_queue_url   = module.queues.result_queue_url
  artifacts_bucket   = module.storage.artifacts_bucket_name
}

module "api_gateway" {
  source                 = "./modules/api_gateway"
  project                = var.project
  env                    = var.env
  api_handler_arn        = module.compute.api_handler_function_arn
  api_handler_invoke_arn = module.compute.api_handler_invoke_arn
  user_pool_id           = module.auth.user_pool_id
  user_pool_client_id    = module.auth.user_pool_client_id
  cognito_endpoint       = module.auth.cognito_domain
}

module "frontend" {
  source                          = "./modules/frontend"
  project                         = var.project
  env                             = var.env
  frontend_bucket_id              = module.storage.frontend_bucket_id
  frontend_bucket_arn             = module.storage.frontend_bucket_arn
  frontend_bucket_regional_domain = module.storage.frontend_bucket_regional_domain
}

module "observability" {
  source  = "./modules/observability"
  project = var.project
  env     = var.env

  lambda_function_names = {
    for k, arn in module.compute.function_arns :
    k => "${var.project}-${replace(k, "_", "-")}-${var.env}"
  }

  task_dlq_name   = "${var.project}-task-queue-dlq-${var.env}"
  result_dlq_name = "${var.project}-result-queue-dlq-${var.env}"
  alarm_email     = var.alarm_email
}
