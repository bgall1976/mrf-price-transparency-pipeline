output "bucket_bronze_name" {
  description = "Name of the bronze S3 bucket"
  value       = aws_s3_bucket.bronze.id
}

output "bucket_bronze_arn" {
  description = "ARN of the bronze S3 bucket"
  value       = aws_s3_bucket.bronze.arn
}

output "bucket_silver_name" {
  description = "Name of the silver S3 bucket"
  value       = aws_s3_bucket.silver.id
}

output "bucket_silver_arn" {
  description = "ARN of the silver S3 bucket"
  value       = aws_s3_bucket.silver.arn
}

output "bucket_gold_name" {
  description = "Name of the gold S3 bucket"
  value       = aws_s3_bucket.gold.id
}

output "bucket_gold_arn" {
  description = "ARN of the gold S3 bucket"
  value       = aws_s3_bucket.gold.arn
}

output "glue_database_name" {
  description = "Name of the Glue catalog database"
  value       = aws_glue_catalog_database.mrf.name
}

output "glue_role_arn" {
  description = "ARN of the Glue IAM role"
  value       = aws_iam_role.glue_role.arn
}
