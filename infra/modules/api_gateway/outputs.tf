output "api_endpoint" {
  description = "HTTP API endpoint URL"
  value       = aws_apigatewayv2_api.main.api_endpoint
}

output "api_id" {
  description = "HTTP API ID"
  value       = aws_apigatewayv2_api.main.id
}

output "execution_arn" {
  description = "HTTP API execution ARN (used for Lambda resource-based policies)"
  value       = aws_apigatewayv2_api.main.execution_arn
}
