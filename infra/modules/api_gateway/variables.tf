variable "project" {
  description = "Project name"
  type        = string
}

variable "env" {
  description = "Deployment environment"
  type        = string
}

variable "api_handler_arn" {
  description = "API handler Lambda function ARN"
  type        = string
}

variable "api_handler_invoke_arn" {
  description = "API handler Lambda invoke ARN"
  type        = string
}

variable "user_pool_id" {
  description = "Cognito User Pool ID"
  type        = string
}

variable "user_pool_client_id" {
  description = "Cognito User Pool Client ID (audience for JWT authorizer)"
  type        = string
}

variable "cognito_endpoint" {
  description = "Cognito hosted domain URL (issuer base for JWT authorizer)"
  type        = string
}
