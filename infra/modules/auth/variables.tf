variable "project" {
  description = "Project name"
  type        = string
}

variable "env" {
  description = "Deployment environment"
  type        = string
}

variable "cognito_callback_urls" {
  description = "Allowed OAuth callback URLs"
  type        = list(string)
}

variable "cognito_logout_urls" {
  description = "Allowed OAuth logout URLs"
  type        = list(string)
}
