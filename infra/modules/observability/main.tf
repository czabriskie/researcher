locals {
  tags = {
    Project     = var.project
    Environment = var.env
  }
}

# ── SNS topic for alarm notifications ────────────────────────────────────────

resource "aws_sns_topic" "alarms" {
  name = "${var.project}-alarms-${var.env}"
  tags = local.tags
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.alarm_email != "" ? 1 : 0
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

# ── Lambda error-rate alarms (one per function) ───────────────────────────────

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  for_each = var.lambda_function_names

  alarm_name          = "${var.project}-${each.key}-errors-${var.env}"
  alarm_description   = "Lambda ${each.value} error count >= 5 in 5 minutes"
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = each.value }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 5
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  ok_actions          = [aws_sns_topic.alarms.arn]

  tags = local.tags
}

# ── Lambda throttle alarms ────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "lambda_throttles" {
  for_each = var.lambda_function_names

  alarm_name          = "${var.project}-${each.key}-throttles-${var.env}"
  alarm_description   = "Lambda ${each.value} throttles >= 10 in 5 minutes"
  namespace           = "AWS/Lambda"
  metric_name         = "Throttles"
  dimensions          = { FunctionName = each.value }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 10
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]

  tags = local.tags
}

# ── SQS DLQ depth alarms ─────────────────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "task_dlq_depth" {
  alarm_name          = "${var.project}-task-dlq-depth-${var.env}"
  alarm_description   = "Messages visible in task DLQ >= 1 (worker failures)"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = var.task_dlq_name }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]

  tags = local.tags
}

resource "aws_cloudwatch_metric_alarm" "result_dlq_depth" {
  alarm_name          = "${var.project}-result-dlq-depth-${var.env}"
  alarm_description   = "Messages visible in result DLQ >= 1 (result processing failures)"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = var.result_dlq_name }
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]

  tags = local.tags
}

# ── CloudWatch Insights query (saved) ────────────────────────────────────────
# Surfaces all ERROR-level events across Lambda log groups for this project.

resource "aws_cloudwatch_query_definition" "errors" {
  name = "${var.project}/${var.env}/all-lambda-errors"

  log_group_names = [
    for name in values(var.lambda_function_names) :
    "/aws/lambda/${name}"
  ]

  query_string = <<-EOT
    fields @timestamp, @message, correlation_id
    | filter @message like /ERROR/
    | sort @timestamp desc
    | limit 200
  EOT
}
