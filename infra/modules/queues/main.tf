locals {
  tags = {
    Project     = var.project
    Environment = var.env
  }
}

# ── Task queue ────────────────────────────────────────────────────────────────

resource "aws_sqs_queue" "task_dlq" {
  name                      = "${var.project}-task-queue-dlq-${var.env}"
  message_retention_seconds = 86400
  sqs_managed_sse_enabled   = true

  tags = local.tags
}

resource "aws_sqs_queue" "task" {
  name                       = "${var.project}-task-queue-${var.env}"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 86400
  sqs_managed_sse_enabled    = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.task_dlq.arn
    maxReceiveCount     = 3
  })

  tags = local.tags
}

# ── Result queue ──────────────────────────────────────────────────────────────

resource "aws_sqs_queue" "result_dlq" {
  name                      = "${var.project}-result-queue-dlq-${var.env}"
  message_retention_seconds = 86400
  sqs_managed_sse_enabled   = true

  tags = local.tags
}

resource "aws_sqs_queue" "result" {
  name                       = "${var.project}-result-queue-${var.env}"
  visibility_timeout_seconds = 60
  message_retention_seconds  = 86400
  sqs_managed_sse_enabled    = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.result_dlq.arn
    maxReceiveCount     = 3
  })

  tags = local.tags
}
