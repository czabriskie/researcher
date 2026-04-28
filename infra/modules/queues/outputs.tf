output "task_queue_url" {
  description = "Task SQS queue URL"
  value       = aws_sqs_queue.task.url
}

output "task_queue_arn" {
  description = "Task SQS queue ARN"
  value       = aws_sqs_queue.task.arn
}

output "task_dlq_url" {
  description = "Task dead-letter queue URL"
  value       = aws_sqs_queue.task_dlq.url
}

output "task_dlq_arn" {
  description = "Task dead-letter queue ARN"
  value       = aws_sqs_queue.task_dlq.arn
}

output "result_queue_url" {
  description = "Result SQS queue URL"
  value       = aws_sqs_queue.result.url
}

output "result_queue_arn" {
  description = "Result SQS queue ARN"
  value       = aws_sqs_queue.result.arn
}

output "result_dlq_url" {
  description = "Result dead-letter queue URL"
  value       = aws_sqs_queue.result_dlq.url
}

output "result_dlq_arn" {
  description = "Result dead-letter queue ARN"
  value       = aws_sqs_queue.result_dlq.arn
}
