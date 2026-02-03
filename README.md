# 💰 MRF Price Transparency Pipeline

A complete, production-ready data engineering portfolio project demonstrating healthcare price transparency data processing using **free-tier services only**.

Process Machine Readable Files (MRFs) from major health insurers to analyze negotiated rates, build price comparison tools, and enable healthcare cost transparency.

![Pipeline Status](https://img.shields.io/badge/pipeline-operational-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![dbt](https://img.shields.io/badge/dbt-1.7+-orange)
![Healthcare](https://img.shields.io/badge/domain-healthcare-red)

---

## 🎯 Project Overview

The **No Surprises Act** requires health insurers to publish Machine Readable Files containing their negotiated rates with healthcare providers. These files are massive (often 10GB+ compressed), deeply nested JSON, and challenging to process.

This project demonstrates how to build a **production-grade pipeline** to:
- 📥 **Ingest** MRF Table of Contents and rate files from major payers
- ⚡ **Process** multi-gigabyte nested JSON efficiently with Spark
- 🔄 **Transform** raw data into analytics-ready dimensional models with dbt
- ✅ **Validate** data quality with Great Expectations
- 📊 **Visualize** price variations across providers and geographies

---

## 🏗️ Architecture Overview

```mermaid
flowchart TB
    subgraph SOURCES["📥 Data Sources"]
        TOC[("MRF Table of Contents<br/>JSON Index Files")]
        MRF[("Machine Readable Files<br/>Negotiated Rates JSON")]
        NPI[("NPPES Registry<br/>Provider Data")]
        CMS[("CMS Data<br/>Procedure Codes")]
    end

    subgraph INGESTION["Step 2: Ingestion"]
        MONITOR["TOC Monitor<br/>(Python Scraper)"]
        DOWNLOADER["MRF Downloader<br/>(Async Python)"]
    end

    subgraph STORAGE["Step 1: Infrastructure"]
        S3_BRONZE[("S3 Bronze<br/>Raw JSON/GZIP")]
        S3_SILVER[("S3 Silver<br/>Cleaned Parquet")]
        S3_GOLD[("S3 Gold<br/>Star Schema")]
        GLUE["AWS Glue<br/>Data Catalog"]
    end

    subgraph PROCESSING["Step 3: Processing"]
        SPARK["Databricks<br/>Community Edition"]
        FLATTEN["JSON Flattener<br/>(PySpark UDFs)"]
    end

    subgraph TRANSFORM["Step 4: Transformation"]
        DBT["dbt Core<br/>(Open Source)"]
        SCD["SCD Type 2<br/>Provider History"]
    end

    subgraph QUALITY["Step 5: Data Quality"]
        GX["Great Expectations<br/>(Open Source)"]
        VALIDATE["Schema Validation<br/>Rate Checks"]
    end

    subgraph ORCHESTRATION["Step 6: Orchestration"]
        AIRFLOW["Apache Airflow<br/>(Docker)"]
        SCHEDULE["Daily TOC Scan<br/>Weekly Full Load"]
    end

    subgraph SERVING["Step 7: Visualization"]
        STREAMLIT["Streamlit<br/>Price Comparison"]
        POWERBI["Power BI<br/>Executive Dashboard"]
    end

    subgraph MONITORING["Cross-Cutting"]
        TERRAFORM["Terraform<br/>IaC"]
        GRAFANA["Grafana Cloud<br/>Pipeline Metrics"]
    end

    SOURCES --> INGESTION
    INGESTION --> S3_BRONZE
    S3_BRONZE --> SPARK
    SPARK --> FLATTEN
    FLATTEN --> S3_SILVER
    S3_SILVER --> DBT
    DBT --> SCD
    SCD --> GX
    GX --> S3_GOLD
    S3_GOLD --> GLUE
    GLUE --> SERVING
    
    AIRFLOW -.->|orchestrates| INGESTION
    AIRFLOW -.->|orchestrates| SPARK
    AIRFLOW -.->|orchestrates| DBT
    AIRFLOW -.->|orchestrates| GX
    
    TERRAFORM -.->|provisions| STORAGE
    GRAFANA -.->|monitors| AIRFLOW
```

---

## 📁 Project Structure

```
mrf-price-transparency-pipeline/
├── 01-infrastructure/          # Terraform + S3 + Glue setup
│   ├── README.md
│   ├── terraform/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   └── s3.tf
│   └── scripts/
│       └── bootstrap.sh
├── 02-ingestion/               # MRF downloaders + TOC monitors
│   ├── README.md
│   ├── scrapers/
│   │   ├── toc_monitor.py
│   │   ├── mrf_downloader.py
│   │   └── payer_configs/
│   └── scripts/
│       └── setup_ingestion.sh
├── 03-processing/              # PySpark notebooks + jobs
│   ├── README.md
│   ├── notebooks/
│   │   ├── 01_explore_mrf_structure.py
│   │   ├── 02_flatten_in_network.py
│   │   └── 03_parse_provider_references.py
│   └── jobs/
│       ├── bronze_to_silver.py
│       └── incremental_load.py
├── 04-transformation/          # dbt models (bronze → silver → gold)
│   ├── README.md
│   ├── dbt_project.yml
│   ├── packages.yml
│   ├── profiles/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── macros/
│   ├── tests/
│   ├── seeds/
│   └── snapshots/
├── 05-quality/                 # Great Expectations suites
│   ├── README.md
│   └── great_expectations/
│       ├── checkpoints/
│       ├── expectations/
│       └── great_expectations.yml
├── 06-orchestration/           # Airflow DAGs
│   ├── README.md
│   ├── docker-compose.yml
│   ├── dags/
│   │   ├── mrf_daily_toc_scan.py
│   │   ├── mrf_weekly_full_load.py
│   │   └── mrf_dbt_transform.py
│   └── plugins/
├── 07-visualization/           # Streamlit dashboard
│   ├── README.md
│   └── streamlit/
│       ├── app.py
│       ├── pages/
│       └── requirements.txt
├── config/                     # Configuration files
│   ├── payers.yml
│   └── logging.yml
├── tests/                      # Integration tests
│   ├── test_ingestion.py
│   └── test_transformations.py
├── docs/                       # Additional documentation
│   ├── MRF_SCHEMA_GUIDE.md
│   ├── PAYER_ONBOARDING.md
│   └── images/
└── .github/
    └── workflows/
        └── ci.yml
```

---

## 🚀 Quick Start

> **📖 New to this project?** Follow the complete **[Getting Started Guide](./GETTING_STARTED.md)** for detailed step-by-step instructions.

### Prerequisites

- Docker & Docker Compose
- Python 3.10+
- AWS Account (free tier)
- Databricks Community Edition account

### 1. Clone and Setup

```bash
git clone https://github.com/bgall1976/mrf-price-transparency-pipeline.git
cd mrf-price-transparency-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

```bash
aws configure
# Enter your AWS Access Key, Secret, and region (us-east-1 recommended for free tier)
```

### 3. Deploy Infrastructure

```bash
cd 01-infrastructure/terraform
terraform init
terraform plan
terraform apply
```

### 4. Run Initial Ingestion

```bash
cd ../../02-ingestion

# Monitor TOC files for a specific payer
python scrapers/toc_monitor.py --payer aetna --output s3://your-bucket/bronze/

# Download sample MRF file
python scrapers/mrf_downloader.py --url "https://example.com/mrf.json.gz" --output s3://your-bucket/bronze/
```

### 5. Process with Spark

```bash
cd ../03-processing

# Upload notebook to Databricks Community Edition
# Or run locally with PySpark
spark-submit jobs/bronze_to_silver.py
```

### 6. Transform with dbt

```bash
cd ../04-transformation

# Install dbt packages
dbt deps

# Run transformations
dbt seed   # Load reference data
dbt run    # Build models
dbt test   # Validate
```

### 7. Start Services

```bash
# Start Airflow
cd ../06-orchestration
docker-compose up -d

# Start Streamlit Dashboard
cd ../07-visualization/streamlit
streamlit run app.py
```

### 8. Access Dashboards

| Service | URL | Credentials |
|---------|-----|-------------|
| Airflow | http://localhost:8080 | airflow / airflow |
| Streamlit | http://localhost:8501 | — |
| Grafana | https://grafana.com | Your account |

---

## 🎯 Key Features

| Feature | Implementation | Free Tier Limit |
|---------|---------------|-----------------|
| **TOC Monitoring** | Python + Requests | Unlimited |
| **MRF Download** | Async Python | Unlimited |
| **Storage** | AWS S3 | 5GB / 12 months |
| **Processing** | Databricks Community | 15GB cluster |
| **Transformation** | dbt Core | Unlimited |
| **Quality** | Great Expectations | Unlimited |
| **Orchestration** | Airflow (Docker) | Unlimited |
| **Visualization** | Streamlit Cloud | 1 app free |
| **Monitoring** | Grafana Cloud | 10K metrics |
| **IaC** | Terraform | Unlimited |

---

## 📊 Data Model

### Understanding MRF Structure

Machine Readable Files follow CMS schema with deeply nested JSON:

```
MRF File (10GB+)
├── reporting_entity_name: "Aetna"
├── reporting_entity_type: "health_insurance_issuer"
├── plan_name: "Aetna Open Access"
├── plan_id: "12345"
├── plan_market_type: "individual"
├── in_network: [                          # Array of rate objects
│   ├── negotiation_arrangement: "ffs"
│   ├── name: "Office Visit"
│   ├── billing_code_type: "CPT"
│   ├── billing_code: "99213"
│   ├── negotiated_rates: [                # Rates by provider group
│   │   ├── provider_groups: [
│   │   │   └── npi: [1234567890, ...]
│   │   │   └── tin: {...}
│   │   └── negotiated_prices: [
│   │       ├── negotiated_rate: 125.00
│   │       ├── negotiated_type: "negotiated"
│   │       ├── service_code: ["11", "22"]
│   │       └── billing_class: "professional"
│   └── ...
└── provider_references: [...]             # Provider lookup table
```

### Bronze Layer (Raw)
- `raw_mrf_metadata` - File-level metadata
- `raw_in_network` - Exploded rate arrays
- `raw_provider_references` - Provider lookup data

### Silver Layer (Cleaned)
- `stg_negotiated_rates` - Flattened, typed rate records
- `stg_providers` - Deduplicated provider data with NPI validation
- `stg_procedures` - Billing codes with descriptions
- `stg_payers` - Payer/plan information

### Gold Layer (Analytics)

```mermaid
erDiagram
    fact_negotiated_rates ||--o{ dim_provider : "provider_key"
    fact_negotiated_rates ||--o{ dim_procedure : "procedure_key"
    fact_negotiated_rates ||--o{ dim_payer : "payer_key"
    fact_negotiated_rates ||--o{ dim_date : "effective_date_key"
    fact_negotiated_rates ||--o{ dim_geography : "geography_key"
    
    fact_negotiated_rates {
        string rate_key PK
        string provider_key FK
        string procedure_key FK
        string payer_key FK
        int effective_date_key FK
        int geography_key FK
        decimal negotiated_rate
        string negotiated_type
        string billing_class
        array service_codes
    }
    
    dim_provider {
        string provider_key PK
        string npi
        string provider_name
        string specialty
        string practice_name
        string city
        string state
        string zip_code
        boolean is_current
        timestamp valid_from
        timestamp valid_to
    }
    
    dim_procedure {
        string procedure_key PK
        string billing_code
        string billing_code_type
        string procedure_name
        string category
        boolean is_surgical
    }
    
    dim_payer {
        string payer_key PK
        string payer_name
        string plan_name
        string plan_id
        string market_type
    }
    
    dim_geography {
        int geography_key PK
        string zip3
        string city
        string state
        string region
    }
    
    dim_date {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
    }
```

### Aggregate Tables
- `agg_rate_by_procedure_geo` - Average rates by procedure and geography
- `agg_rate_variance` - Rate variance across payers for same procedure
- `agg_provider_rate_profile` - Provider pricing patterns

---

## 📈 Sample Insights

The pipeline generates actionable insights including:

- **Price Variance Analysis** - Same procedure, different prices across payers
- **Geographic Price Maps** - Regional cost variations by ZIP3
- **Provider Rate Rankings** - Highest/lowest cost providers by specialty
- **Payer Comparison** - Side-by-side rate comparison across insurers
- **Trend Analysis** - Rate changes over time (with SCD Type 2)

### Example Queries

**Find cheapest providers for a procedure:**
```sql
SELECT 
    p.provider_name,
    p.city,
    p.state,
    f.negotiated_rate,
    py.payer_name
FROM fact_negotiated_rates f
JOIN dim_provider p ON f.provider_key = p.provider_key
JOIN dim_procedure pr ON f.procedure_key = pr.procedure_key
JOIN dim_payer py ON f.payer_key = py.payer_key
WHERE pr.billing_code = '99213'  -- Office visit
  AND p.state = 'MA'
  AND p.is_current = true
ORDER BY f.negotiated_rate ASC
LIMIT 20;
```

**Rate variance by payer:**
```sql
SELECT 
    pr.billing_code,
    pr.procedure_name,
    MIN(f.negotiated_rate) as min_rate,
    MAX(f.negotiated_rate) as max_rate,
    AVG(f.negotiated_rate) as avg_rate,
    MAX(f.negotiated_rate) - MIN(f.negotiated_rate) as rate_spread,
    COUNT(DISTINCT py.payer_name) as payer_count
FROM fact_negotiated_rates f
JOIN dim_procedure pr ON f.procedure_key = pr.procedure_key
JOIN dim_payer py ON f.payer_key = py.payer_key
GROUP BY pr.billing_code, pr.procedure_name
HAVING COUNT(DISTINCT py.payer_name) > 3
ORDER BY rate_spread DESC;
```

---

## 🛠️ Technology Stack

| Layer | Technology | Why This Choice |
|-------|------------|-----------------|
| Infrastructure | Terraform | Industry-standard IaC |
| Storage | S3 + Parquet | Cost-effective, columnar |
| Catalog | AWS Glue | Native S3 integration |
| Processing | PySpark | Handles 10GB+ JSON files |
| Transformation | dbt | SQL-first, testable, documented |
| Quality | Great Expectations | Most mature data quality framework |
| Orchestration | Airflow | De facto standard |
| Visualization | Streamlit | Python-native, free hosting |
| Provider Data | NPPES | Official NPI registry |

---

## 📚 Step-by-Step Guides

Each component has detailed documentation:

1. **[Infrastructure Setup](./01-infrastructure/README.md)** - Terraform, S3, Glue
2. **[Data Ingestion](./02-ingestion/README.md)** - TOC monitoring, MRF download
3. **[Data Processing](./03-processing/README.md)** - PySpark JSON flattening
4. **[Data Transformation](./04-transformation/README.md)** - dbt models
5. **[Data Quality](./05-quality/README.md)** - Great Expectations
6. **[Orchestration](./06-orchestration/README.md)** - Airflow DAGs
7. **[Visualization](./07-visualization/README.md)** - Streamlit dashboard

---

## 🧪 Testing

```bash
# Run unit tests
pytest tests/

# Run data quality checks
great_expectations checkpoint run mrf_rates_checkpoint

# Validate dbt models
cd 04-transformation && dbt test

# Test ingestion pipeline
python -m pytest tests/test_ingestion.py -v
```

---

## 🏥 Supported Payers

| Payer | TOC URL | Status |
|-------|---------|--------|
| Aetna | [Link](https://health1.aetna.com/app/public/#/one/insurerCode=AETNA_I&brandCode=ALICSI/machine-readable-transparency-in-coverage) | ✅ Active |
| UnitedHealthcare | [Link](https://transparency-in-coverage.uhc.com/) | ✅ Active |
| Cigna | [Link](https://www.cigna.com/legal/compliance/machine-readable-files) | ✅ Active |
| Anthem | [Link](https://www.anthem.com/machine-readable-file/search/) | ✅ Active |
| Humana | [Link](https://developers.humana.com/transparency-in-coverage) | ✅ Active |

See **[PAYER_ONBOARDING.md](./docs/PAYER_ONBOARDING.md)** to add new payers.

---

## 🔄 SCD Type 2 Implementation

Provider rates change over time. We track this history using SCD Type 2:

```sql
-- Track provider rate changes over time
SELECT 
    provider_name,
    negotiated_rate,
    valid_from,
    valid_to,
    CASE WHEN is_current THEN 'Current' ELSE 'Historical' END as status
FROM dim_provider_rates
WHERE provider_npi = '1234567890'
  AND procedure_code = '99213'
ORDER BY valid_from;
```

| provider_name | rate | valid_from | valid_to | status |
|---------------|------|------------|----------|--------|
| Dr. Smith | $125 | 2023-01-01 | 2024-03-15 | Historical |
| Dr. Smith | $135 | 2024-03-15 | NULL | Current |

---

## 📋 Compliance & Legal

- **HIPAA**: MRF data is **not PHI** - it contains negotiated rates, not patient information
- **No Surprises Act**: This project helps organizations comply with transparency requirements
- **Data Usage**: MRF data is publicly available per federal mandate

---

## 🤝 Contributing

Contributions welcome! Please read [CONTRIBUTING.md](./docs/CONTRIBUTING.md) first.

Priority areas:
- Additional payer integrations
- Performance optimizations for large files
- Enhanced visualization components

---

## 📄 License

MIT License - see [LICENSE](./LICENSE) for details.

---

## 🙏 Acknowledgments

- [CMS](https://www.cms.gov/healthplan-price-transparency) for the transparency mandate
- [NPPES](https://npiregistry.cms.hhs.gov/) for provider data
- [dbt Labs](https://www.getdbt.com/) for the transformation framework
- [Great Expectations](https://greatexpectations.io/) for data quality
- [Apache Airflow](https://airflow.apache.org/) for orchestration

---

## 📞 Contact

Built by **Brendan Gallagher** - [GitHub](https://github.com/bgall1976)

*Demonstrating modern data engineering for healthcare price transparency.*
