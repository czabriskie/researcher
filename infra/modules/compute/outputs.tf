output "api_handler_function_arn" {
  description = "API handler Lambda function ARN"
  value       = aws_lambda_function.functions["api_handler"].arn
}

output "api_handler_invoke_arn" {
  description = "API handler Lambda invoke ARN (used in API Gateway integration)"
  value       = aws_lambda_function.functions["api_handler"].invoke_arn
}

output "orchestrator_function_arn" {
  description = "Orchestrator Lambda function ARN"
  value       = aws_lambda_function.functions["orchestrator"].arn
}

output "shared_layer_arn" {
  description = "Shared Lambda layer ARN"
  value       = aws_lambda_layer_version.shared.arn
}

output "function_arns" {
  description = "Map of all Lambda function ARNs keyed by logical name"
  value       = { for k, fn in aws_lambda_function.functions : k => fn.arn }
}
