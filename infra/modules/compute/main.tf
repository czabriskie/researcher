locals {
  tags = {
    Project     = var.project
    Environment = var.env
  }

  # Per-function configuration map drives all for_each resources
  lambda_configs = {
    api_handler = {
      name_suffix = "api-handler"
      timeout     = 30
      memory      = 256
      environment = {
        DB_SECRET_ARN    = var.db_secret_arn
        TASK_QUEUE_URL   = var.task_queue_url
        RESULT_QUEUE_URL = var.result_queue_url
        ARTIFACTS_BUCKET = var.artifacts_bucket
        ENV              = var.env
      }
    }
    orchestrator = {
      name_suffix = "orchestrator"
      timeout     = 900
      memory      = 512
      environment = {
        DB_SECRET_ARN    = var.db_secret_arn
        TASK_QUEUE_URL   = var.task_queue_url
        RESULT_QUEUE_URL = var.result_queue_url
        ARTIFACTS_BUCKET = var.artifacts_bucket
        ENV              = var.env
        LLM_SECRET_ARN   = var.llm_secret_arn
      }
    }
    worker_web_search = {
      name_suffix = "worker-web-search"
      timeout     = 60
      memory      = 256
      environment = {
        DB_SECRET_ARN     = var.db_secret_arn
        ARTIFACTS_BUCKET  = var.artifacts_bucket
        ENV               = var.env
        SERPER_SECRET_ARN = var.serper_secret_arn
      }
    }
    worker_scraper = {
      name_suffix = "worker-scraper"
      timeout     = 120
      memory      = 512
      environment = {
        DB_SECRET_ARN    = var.db_secret_arn
        ARTIFACTS_BUCKET = var.artifacts_bucket
        ENV              = var.env
      }
    }
    worker_enrichment = {
      name_suffix = "worker-enrichment"
      timeout     = 60
      memory      = 256
      environment = {
        DB_SECRET_ARN    = var.db_secret_arn
        ARTIFACTS_BUCKET = var.artifacts_bucket
        ENV              = var.env
      }
    }
    worker_scorer = {
      name_suffix = "worker-scorer"
      timeout     = 60
      memory      = 256
      environment = {
        DB_SECRET_ARN    = var.db_secret_arn
        ARTIFACTS_BUCKET = var.artifacts_bucket
        ENV              = var.env
        LLM_SECRET_ARN   = var.llm_secret_arn
      }
    }
  }

  # Keys of functions that should be triggered by the task queue
  worker_keys = toset(["worker_web_search", "worker_scraper", "worker_enrichment", "worker_scorer"])
}

# ── Placeholder ZIP files (replaced by deploy.sh with real code) ──────────────

data "archive_file" "placeholder" {
  type        = "zip"
  output_path = "${path.module}/placeholder.zip"

  source {
    content  = "def lambda_handler(event, context):\n    return {'statusCode': 200, 'body': 'placeholder'}\n"
    filename = "handler.py"
  }
}

data "archive_file" "layer_placeholder" {
  type        = "zip"
  output_path = "${path.module}/layer_placeholder.zip"

  source {
    content  = "# Shared researcher library – placeholder\n"
    filename = "python/shared/__init__.py"
  }
}

# ── IAM ───────────────────────────────────────────────────────────────────────

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# Unified execution policy covering the union of all functions' needs.
# Each function gets its own role so permissions can be tightened per-function later.
data "aws_iam_policy_document" "lambda_execution" {
  statement {
    sid = "VPCNetworkInterface"
    actions = [
      "ec2:CreateNetworkInterface",
      "ec2:DescribeNetworkInterfaces",
      "ec2:DeleteNetworkInterface",
      "ec2:AssignPrivateIpAddresses",
      "ec2:UnassignPrivateIpAddresses",
    ]
    resources = ["*"]
  }

  statement {
    sid = "CloudWatchLogs"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["arn:aws:logs:*:*:*"]
  }

  statement {
    sid     = "SecretsManagerRead"
    actions = ["secretsmanager:GetSecretValue"]
    resources = [
      var.db_secret_arn,
      var.llm_secret_arn,
      var.serper_secret_arn,
    ]
  }

  statement {
    sid = "S3Artifacts"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject",
      "s3:ListBucket",
    ]
    resources = [
      "arn:aws:s3:::${var.artifacts_bucket}",
      "arn:aws:s3:::${var.artifacts_bucket}/*",
    ]
  }

  statement {
    sid = "SQSAccess"
    actions = [
      "sqs:SendMessage",
      "sqs:ReceiveMessage",
      "sqs:DeleteMessage",
      "sqs:GetQueueAttributes",
    ]
    resources = [var.task_queue_arn]
  }
}

resource "aws_iam_role" "lambda" {
  for_each = local.lambda_configs

  name               = "${var.project}-${each.value.name_suffix}-role-${var.env}"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json

  tags = local.tags
}

resource "aws_iam_role_policy" "lambda_execution" {
  for_each = local.lambda_configs

  name   = "execution-policy"
  role   = aws_iam_role.lambda[each.key].id
  policy = data.aws_iam_policy_document.lambda_execution.json
}

# ── CloudWatch Log Groups ─────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "lambda" {
  for_each = local.lambda_configs

  name              = "/aws/lambda/${var.project}-${each.value.name_suffix}-${var.env}"
  retention_in_days = 30

  tags = local.tags
}

# ── Shared Lambda Layer ───────────────────────────────────────────────────────

resource "aws_lambda_layer_version" "shared" {
  layer_name          = "${var.project}-shared-${var.env}"
  filename            = data.archive_file.layer_placeholder.output_path
  source_code_hash    = data.archive_file.layer_placeholder.output_base64sha256
  compatible_runtimes = ["python3.12"]
  description         = "Shared researcher library (placeholder – replaced by deploy.sh)"
}

# ── Lambda Functions ──────────────────────────────────────────────────────────

resource "aws_lambda_function" "functions" {
  for_each = local.lambda_configs

  function_name    = "${var.project}-${each.value.name_suffix}-${var.env}"
  role             = aws_iam_role.lambda[each.key].arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  timeout          = each.value.timeout
  memory_size      = each.value.memory
  filename         = data.archive_file.placeholder.output_path
  source_code_hash = data.archive_file.placeholder.output_base64sha256

  layers = [aws_lambda_layer_version.shared.arn]

  environment {
    variables = each.value.environment
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [var.lambda_sg_id]
  }

  tags = local.tags

  depends_on = [aws_cloudwatch_log_group.lambda]
}

# ── SQS → Worker event source mappings ───────────────────────────────────────

resource "aws_lambda_event_source_mapping" "worker_sqs" {
  for_each = local.worker_keys

  event_source_arn = var.task_queue_arn
  function_name    = aws_lambda_function.functions[each.key].arn
  batch_size       = 1
  enabled          = true
}
