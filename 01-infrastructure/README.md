# 01 - Infrastructure Setup

This module sets up the AWS infrastructure required for the MRF Price Transparency Pipeline using Terraform.

## Components Created

- **S3 Buckets**: Bronze, Silver, and Gold data lake layers
- **AWS Glue**: Data Catalog for schema management
- **IAM Roles**: Least-privilege access policies

## Prerequisites

1. AWS Account (free tier eligible)
2. AWS CLI configured with credentials
3. Terraform >= 1.0.0

## Quick Start

```bash
# Initialize Terraform
cd terraform
terraform init

# Preview changes
terraform plan

# Apply infrastructure
terraform apply

# Note the outputs
terraform output
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        S3 Data Lake                          │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Bronze    │  │   Silver    │  │    Gold     │         │
│  │  (Raw JSON) │──│  (Parquet)  │──│ (Star Schema│         │
│  │             │  │             │  │   Parquet)  │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
│        │                │                │                  │
│        └────────────────┼────────────────┘                  │
│                         │                                   │
│                  ┌──────┴──────┐                           │
│                  │  AWS Glue   │                           │
│                  │  Catalog    │                           │
│                  └─────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

## S3 Bucket Structure

```
s3://mrf-pipeline-{env}/
├── bronze/
│   ├── toc/                    # Table of Contents files
│   │   └── payer={payer}/
│   │       └── date={YYYY-MM-DD}/
│   ├── mrf/                    # Raw MRF files
│   │   └── payer={payer}/
│   │       └── file_id={id}/
│   └── nppes/                  # Provider registry data
├── silver/
│   ├── negotiated_rates/       # Flattened rate data
│   ├── providers/              # Cleaned provider data
│   └── procedures/             # Procedure reference
└── gold/
    ├── fact_negotiated_rates/  # Fact table
    ├── dim_provider/           # Provider dimension
    ├── dim_procedure/          # Procedure dimension
    ├── dim_payer/              # Payer dimension
    └── agg_*/                  # Aggregate tables
```

## Free Tier Limits

| Service | Free Tier | Our Usage |
|---------|-----------|-----------|
| S3 Storage | 5GB/month | ~2-3GB |
| S3 Requests | 20K GET, 2K PUT | ~10K |
| Glue Catalog | 1M objects | ~100 |

## Outputs

After `terraform apply`, you'll get:

```hcl
bucket_bronze_name = "mrf-pipeline-dev-bronze"
bucket_silver_name = "mrf-pipeline-dev-silver"
bucket_gold_name   = "mrf-pipeline-dev-gold"
glue_database_name = "mrf_transparency"
```

## Cleanup

```bash
# Destroy all resources
terraform destroy
```

⚠️ **Warning**: This will delete all data in the S3 buckets!

## Next Steps

After infrastructure is ready, proceed to [02-ingestion](../02-ingestion/README.md).
