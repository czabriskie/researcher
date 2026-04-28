output "tfstate_bucket_name" {
  description = "S3 bucket name for Terraform remote state"
  value       = aws_s3_bucket.tfstate.bucket
}

output "tfstate_lock_table_name" {
  description = "DynamoDB table name for Terraform state locking"
  value       = aws_dynamodb_table.tfstate_lock.name
}

output "account_id" {
  description = "AWS account ID"
  value       = local.account_id
}

output "backend_config_snippet" {
  description = "Update the bucket value in infra/main.tf backend block with this"
  value       = "bucket = \"${aws_s3_bucket.tfstate.bucket}\""
}
