output "artifacts_bucket_name" {
  description = "Artifacts S3 bucket name"
  value       = aws_s3_bucket.artifacts.bucket
}

output "artifacts_bucket_arn" {
  description = "Artifacts S3 bucket ARN"
  value       = aws_s3_bucket.artifacts.arn
}

output "frontend_bucket_id" {
  description = "Frontend S3 bucket ID (same as bucket name)"
  value       = aws_s3_bucket.frontend.id
}

output "frontend_bucket_arn" {
  description = "Frontend S3 bucket ARN"
  value       = aws_s3_bucket.frontend.arn
}

output "frontend_bucket_regional_domain" {
  description = "Frontend S3 bucket regional domain name (used as CloudFront origin)"
  value       = aws_s3_bucket.frontend.bucket_regional_domain_name
}
