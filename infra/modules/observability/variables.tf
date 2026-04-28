variable "project" {
  description = "Project name prefix for all resources"
  type        = string
}

variable "env" {
  description = "Deployment environment (e.g. dev, prod)"
  type        = string
}

variable "lambda_function_names" {
  description = "Map of logical key -> Lambda function name to alarm on"
  type        = map(string)
}

variable "task_dlq_name" {
  description = "Name of the task SQS dead-letter queue"
  type        = string
}

variable "result_dlq_name" {
  description = "Name of the result SQS dead-letter queue"
  type        = string
}

variable "alarm_email" {
  description = "Email address to receive CloudWatch alarm notifications (optional)"
  type        = string
  default     = ""
}
