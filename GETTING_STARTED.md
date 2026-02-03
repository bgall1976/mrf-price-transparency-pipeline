# Getting Started Guide

This guide walks you through setting up the MRF Price Transparency Pipeline from scratch.

## Prerequisites

Before you begin, ensure you have:

- [ ] **Python 3.10+** installed
- [ ] **Docker & Docker Compose** installed
- [ ] **AWS Account** (free tier is sufficient)
- [ ] **Databricks Community Edition** account (free)
- [ ] **Git** installed

## Step 1: Clone the Repository

```bash
git clone https://github.com/bgall1976/mrf-price-transparency-pipeline.git
cd mrf-price-transparency-pipeline
```

## Step 2: Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Configure AWS

### Create AWS Account (if needed)

1. Go to [aws.amazon.com](https://aws.amazon.com)
2. Create a free tier account
3. Enable MFA for security

### Configure AWS CLI

```bash
# Install AWS CLI if needed
pip install awscli

# Configure credentials
aws configure
```

Enter:
- AWS Access Key ID
- AWS Secret Access Key
- Default region: `us-east-1`
- Default output format: `json`

## Step 4: Deploy Infrastructure

```bash
cd 01-infrastructure/terraform

# Initialize Terraform
terraform init

# Preview changes
terraform plan

# Create resources
terraform apply
```

Type `yes` when prompted. Note the output values.

## Step 5: Set Up Databricks Community Edition

1. Go to [community.cloud.databricks.com](https://community.cloud.databricks.com)
2. Sign up for a free account
3. Create a new cluster (use defaults)
4. Upload notebooks from `03-processing/notebooks/`

## Step 6: Run Your First Ingestion

```bash
cd 02-ingestion

# Monitor Aetna's TOC (Table of Contents)
python scrapers/toc_monitor.py --payer aetna --output ./data/bronze/

# This will:
# 1. Fetch Aetna's MRF index
# 2. Parse available files
# 3. Save metadata locally
```

## Step 7: Set Up dbt

```bash
cd 04-transformation

# Copy profile to dbt directory
mkdir -p ~/.dbt
cp profiles/profiles_duckdb.yml ~/.dbt/profiles.yml

# Install packages
dbt deps

# Verify connection
dbt debug

# Load reference data
dbt seed

# Run models (will fail until you have data)
dbt run
```

## Step 8: Start the Dashboard

```bash
cd 07-visualization/streamlit

# Install Streamlit dependencies
pip install streamlit pandas plotly

# Run the app
streamlit run app.py
```

Visit http://localhost:8501 to see the dashboard.

## Step 9: (Optional) Start Airflow

```bash
cd 06-orchestration

# Start Airflow
docker-compose up -d

# Access at http://localhost:8080
# Username: airflow
# Password: airflow
```

## What's Next?

1. **Download actual MRF data** - Use the downloader to fetch real files
2. **Process with Spark** - Run the notebooks in Databricks
3. **Explore the data** - Query your data warehouse
4. **Customize** - Add new payers, modify transformations

## Troubleshooting

### AWS Credentials Error

```
botocore.exceptions.NoCredentialsError
```

Solution: Run `aws configure` and enter valid credentials.

### dbt Connection Error

```
Runtime Error: Database Error
```

Solution: Ensure `~/.dbt/profiles.yml` exists and is valid.

### Terraform State Error

```
Error: Error locking state
```

Solution: Delete `.terraform.lock.hcl` and run `terraform init` again.

## Getting Help

- Check the [docs/](./docs) folder for detailed documentation
- Open an issue on GitHub
- Review the component-specific READMEs

---

🎉 **Congratulations!** You've set up the MRF Price Transparency Pipeline!
