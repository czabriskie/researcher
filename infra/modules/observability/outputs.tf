output "sns_topic_arn" {
  description = "ARN of the SNS topic used for alarm notifications"
  value       = aws_sns_topic.alarms.arn
}

output "alarm_names" {
  description = "List of all CloudWatch alarm names created"
  value = concat(
    [for k, a in aws_cloudwatch_metric_alarm.lambda_errors : a.alarm_name],
    [for k, a in aws_cloudwatch_metric_alarm.lambda_throttles : a.alarm_name],
    [
      aws_cloudwatch_metric_alarm.task_dlq_depth.alarm_name,
      aws_cloudwatch_metric_alarm.result_dlq_depth.alarm_name,
    ]
  )
}
