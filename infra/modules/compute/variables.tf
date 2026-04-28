variable "project" {
  description = "Project name"
  type        = string
}

variable "env" {
  description = "Deployment environment"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for Lambda VPC config"
  type        = list(string)
}

variable "lambda_sg_id" {
  description = "Security group ID for Lambda functions"
  type        = string
}

variable "db_secret_arn" {
  description = "ARN of Secrets Manager secret for DB credentials"
  type        = string
}

variable "llm_secret_arn" {
  description = "ARN of Secrets Manager secret for LLM API key"
  type        = string
}

variable "serper_secret_arn" {
  description = "ARN of Secrets Manager secret for Serper/Brave API key"
  type        = string
}

variable "task_queue_url" {
  description = "SQS task queue URL"
  type        = string
}

variable "task_queue_arn" {
  description = "SQS task queue ARN"
  type        = string
}

variable "result_queue_url" {
  description = "SQS result queue URL"
  type        = string
}

variable "artifacts_bucket" {
  description = "S3 artifacts bucket name"
  type        = string
}
