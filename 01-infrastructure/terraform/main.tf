# =============================================================================
# MRF Price Transparency Pipeline - Infrastructure
# =============================================================================

terraform {
  required_version = ">= 1.0.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "mrf-price-transparency"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# =============================================================================
# S3 Buckets - Data Lake Layers
# =============================================================================

resource "aws_s3_bucket" "bronze" {
  bucket = "${var.project_name}-${var.environment}-bronze"
}

resource "aws_s3_bucket" "silver" {
  bucket = "${var.project_name}-${var.environment}-silver"
}

resource "aws_s3_bucket" "gold" {
  bucket = "${var.project_name}-${var.environment}-gold"
}

# Enable versioning for data lineage
resource "aws_s3_bucket_versioning" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_versioning" "silver" {
  bucket = aws_s3_bucket.silver.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Lifecycle rules to manage costs
resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    id     = "expire-old-versions"
    status = "Enabled"

    noncurrent_version_expiration {
      noncurrent_days = 30
    }
  }

  rule {
    id     = "transition-to-ia"
    status = "Enabled"

    transition {
      days          = 90
      storage_class = "STANDARD_IA"
    }
  }
}

# =============================================================================
# AWS Glue - Data Catalog
# =============================================================================

resource "aws_glue_catalog_database" "mrf" {
  name        = var.glue_database_name
  description = "MRF Price Transparency data catalog"
}

# Bronze layer tables
resource "aws_glue_catalog_table" "raw_mrf_metadata" {
  name          = "raw_mrf_metadata"
  database_name = aws_glue_catalog_database.mrf.name

  table_type = "EXTERNAL_TABLE"

  parameters = {
    "classification" = "json"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.bronze.id}/mrf/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      serialization_library = "org.openx.data.jsonserde.JsonSerDe"
    }

    columns {
      name = "reporting_entity_name"
      type = "string"
    }
    columns {
      name = "reporting_entity_type"
      type = "string"
    }
    columns {
      name = "plan_name"
      type = "string"
    }
    columns {
      name = "plan_id"
      type = "string"
    }
    columns {
      name = "plan_market_type"
      type = "string"
    }
    columns {
      name = "last_updated_on"
      type = "string"
    }
  }
}

# Silver layer tables
resource "aws_glue_catalog_table" "stg_negotiated_rates" {
  name          = "stg_negotiated_rates"
  database_name = aws_glue_catalog_database.mrf.name

  table_type = "EXTERNAL_TABLE"

  parameters = {
    "classification" = "parquet"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.silver.id}/negotiated_rates/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    columns {
      name = "rate_id"
      type = "string"
    }
    columns {
      name = "payer_name"
      type = "string"
    }
    columns {
      name = "plan_name"
      type = "string"
    }
    columns {
      name = "billing_code"
      type = "string"
    }
    columns {
      name = "billing_code_type"
      type = "string"
    }
    columns {
      name = "negotiated_rate"
      type = "decimal(12,2)"
    }
    columns {
      name = "negotiated_type"
      type = "string"
    }
    columns {
      name = "provider_npi"
      type = "string"
    }
    columns {
      name = "service_codes"
      type = "array<string>"
    }
    columns {
      name = "billing_class"
      type = "string"
    }
    columns {
      name = "effective_date"
      type = "date"
    }
  }
}

# =============================================================================
# IAM Roles
# =============================================================================

resource "aws_iam_role" "glue_role" {
  name = "${var.project_name}-glue-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "glue.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "glue_s3_access" {
  name = "${var.project_name}-glue-s3-access"
  role = aws_iam_role.glue_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.bronze.arn,
          "${aws_s3_bucket.bronze.arn}/*",
          aws_s3_bucket.silver.arn,
          "${aws_s3_bucket.silver.arn}/*",
          aws_s3_bucket.gold.arn,
          "${aws_s3_bucket.gold.arn}/*"
        ]
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "glue_service" {
  role       = aws_iam_role.glue_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}
