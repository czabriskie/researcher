output "api_endpoint" {
  description = "API Gateway HTTP API endpoint URL"
  value       = module.api_gateway.api_endpoint
}

output "cloudfront_domain" {
  description = "CloudFront distribution domain for the frontend"
  value       = module.frontend.cloudfront_domain
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (needed for cache invalidation)"
  value       = module.frontend.distribution_id
}

output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = module.auth.user_pool_id
}

output "cognito_client_id" {
  description = "Cognito User Pool Client ID"
  value       = module.auth.user_pool_client_id
}

output "cognito_domain" {
  description = "Cognito hosted UI domain URL"
  value       = module.auth.cognito_domain
}

output "db_cluster_endpoint" {
  description = "Aurora cluster writer endpoint"
  value       = module.database.cluster_endpoint
}

output "artifacts_bucket" {
  description = "S3 artifacts bucket name"
  value       = module.storage.artifacts_bucket_name
}

output "frontend_bucket" {
  description = "S3 frontend bucket name"
  value       = module.storage.frontend_bucket_id
}

output "task_queue_url" {
  description = "SQS task queue URL"
  value       = module.queues.task_queue_url
}

output "result_queue_url" {
  description = "SQS result queue URL"
  value       = module.queues.result_queue_url
}

output "alarms_sns_topic_arn" {
  description = "SNS topic ARN used for CloudWatch alarm notifications"
  value       = module.observability.sns_topic_arn
}
