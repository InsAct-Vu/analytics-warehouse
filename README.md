# Analytics Data Warehouse & ELT Platform

A production-grade analytics data warehouse built with modern ELT architecture, demonstrating enterprise patterns for data engineering at scale.

## Project Overview

This project implements a complete analytics infrastructure for a SaaS business, centralizing data from CRM, property operations, marketing platforms, and finance systems into a dimensional model optimized for business intelligence and decision-making.

**Built with:** PostgreSQL • dbt Core • Apache Airflow • Docker • Python

## Key Features

### Architecture
- **Medallion Pattern**: Bronze (raw) → Silver (staging) → Gold (marts) layered architecture
- **Incremental Loading**: Timestamp-based watermarks minimize processing costs
- **SCD Type 2**: Historical tracking of dimensional changes via dbt snapshots
- **Dimensional Modeling**: Star schema with conformed dimensions

### Data Engineering Patterns
- **Idempotent Pipelines**: Safe to re-run without duplicates using upsert logic
- **Data Quality**: Multi-layer testing strategy (source → staging → marts)
- **Observability**: Load metadata tracking and comprehensive logging
- **Scalability**: Designed for easy migration from Postgres to BigQuery

### Technology Choices

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Warehouse** | PostgreSQL 15 | Local dev with BigQuery-compatible SQL |
| **Transformation** | dbt Core 1.7 | SQL-based ELT with testing framework |
| **Orchestration** | Apache Airflow 2.8 | Workflow management and scheduling |
| **Ingestion** | Python 3.11 | Flexible data loading with pandas/SQLAlchemy |
| **Infrastructure** | Docker Compose | Reproducible local development environment |

## Quick Start

### Prerequisites
- Docker Desktop
- Python 3.11+
- 8GB RAM recommended

### Setup (< 5 minutes)

```bash
# Clone repository
git clone <repository-url>
cd analytics-warehouse

# Initial setup
make setup

# Start all services
make start
```

Wait 60 seconds for services to initialize, then access:
- **Airflow UI**: http://localhost:8080 (admin/admin)
- **PostgreSQL**: localhost:5432

### Run the Pipeline

```bash
# Execute full ELT pipeline
make ingest    # Load raw data
make dbt-run   # Transform data through staging → marts
make dbt-test  # Validate data quality

# Or trigger via Airflow UI
# Navigate to DAGs → analytics_warehouse_etl → Trigger DAG
```

## Data Architecture

### Source Systems
- **CRM**: Leads, deals, pipeline stages
- **Property Operations**: Units, occupancy, revenue
- **Marketing**: Google Ads, Facebook Ads campaigns
- **Finance**: Invoices, payments

### Data Model

#### Fact Tables (Transaction Grain)
- `fact_revenue` - Revenue transactions by property/date
- `fact_occupancy` - Daily occupancy snapshots by property
- `fact_marketing_spend` - Ad performance by campaign/date
- `fact_sales_pipeline` - Deal pipeline progression

#### Dimension Tables
- `dim_date` - Calendar dimension (SCD Type 0)
- `dim_customer` - Customer attributes (SCD Type 2)
- `dim_property` - Property/unit attributes (SCD Type 2)
- `dim_campaign` - Marketing campaigns (SCD Type 2)

### Pipeline Flow

```
CSV Sources
    ↓
[Python Ingestion] → Raw Tables (Bronze Layer)
    ↓
[dbt Staging] → Cleaned Data (Silver Layer)
    ↓
[dbt Snapshots] → SCD Type 2 Tracking
    ↓
[dbt Marts] → Dimensional Model (Gold Layer)
    ↓
BI Tools / Analytics
```

## Project Structure

```
analytics-warehouse/
├── data/                    # Mock CSV source data
│   ├── crm/
│   ├── property/
│   ├── marketing/
│   └── finance/
│
├── ingestion/               # Python ELT ingestion layer
│   ├── config.py           # Database connection config
│   ├── incremental_loader.py  # Reusable loading framework
│   ├── crm_ingest.py       # CRM data ingestion
│   └── ...
│
├── dbt/                     # dbt transformation layer
│   ├── models/
│   │   ├── staging/        # Silver layer (cleaned data)
│   │   ├── intermediate/   # Reusable transformations
│   │   └── marts/          # Gold layer (dimensional model)
│   ├── snapshots/          # SCD Type 2 snapshots
│   ├── macros/             # Custom SQL functions
│   └── tests/              # Data quality tests
│
├── airflow/
│   └── dags/
│       └── analytics_pipeline.py  # Main orchestration DAG
│
├── sql/                     # Database initialization
│   ├── init/               # Schema creation
│   └── raw/                # Raw table DDL
│
├── scripts/
│   └── generate_mock_data.py  # Realistic data generation
│
├── docs/                    # Technical documentation
│   ├── architecture.md
│   └── data_dictionary.md
│
├── docker-compose.yml       # Service definitions
├── Makefile                 # Common operations
└── README.md
```

## Key Design Decisions

### Why ELT over ETL?
- **Leverages warehouse compute**: Transformations run in-database for performance
- **Version control**: All SQL transformations tracked in git via dbt
- **Testing**: dbt's testing framework validates data quality
- **Scalability**: Separates ingestion from transformation for independent scaling

### Why PostgreSQL for Local Development?
- **BigQuery compatibility**: Uses standard SQL for easy migration
- **No cloud costs**: Fully functional locally without cloud accounts
- **Fast iteration**: Instant schema changes and testing
- **Production path**: Swap connection strings to deploy to BigQuery

### Why Medallion Architecture?
- **Separation of concerns**: Clear boundaries between raw, cleaned, and analytics-ready data
- **Data replay**: Raw layer preserves original data for reprocessing
- **Quality gates**: Testing at each layer catches issues early
- **Multi-consumer support**: Different teams can consume appropriate layer

## Data Quality & Testing

### Testing Strategy
1. **Source Tests**: Freshness checks, uniqueness, not-null constraints
2. **Staging Tests**: Referential integrity, accepted values, business rules
3. **Mart Tests**: Cross-table reconciliation, measure validation
4. **Custom Tests**: Revenue reconciliation, occupancy rate validation

### Example Tests
```bash
# Run all tests
make dbt-test

# Test specific layer
dbt test --select staging
dbt test --select marts

# Test specific model
dbt test --select stg_crm__leads
```

## Incremental Loading

All ingestion scripts support incremental loading using high watermark pattern:

```python
# Pseudocode for incremental logic
last_processed = get_high_watermark(table, timestamp_column)
new_data = source_data.where(timestamp > last_processed)
upsert(target_table, new_data)
log_metadata(rows_processed, new_watermark)
```

**Benefits**:
- Reduces processing time by 90%+
- Minimizes data transfer costs
- Maintains full audit trail

## Monitoring & Observability

### Load Metadata Tracking
```sql
SELECT * FROM raw.load_metadata
ORDER BY load_timestamp DESC
LIMIT 10;
```

### Source Freshness
```bash
dbt source freshness
```

### dbt Documentation
```bash
make dbt-docs
# Opens interactive data catalog with lineage graphs
```

## Production Deployment

### Migration to BigQuery

1. Update `dbt/profiles.yml`:
```yaml
prod:
  type: bigquery
  project: your-gcp-project
  dataset: analytics_warehouse
```

2. Update ingestion scripts to load from cloud storage:
```python
# Read from GCS instead of local CSV
df = pd.read_csv('gs://bucket/data/crm/leads.csv')
```

3. Deploy Airflow to Cloud Composer or MWAA

### Infrastructure as Code
For production deployment, recommend:
- Terraform for BigQuery/GCS provisioning
- Cloud Composer for managed Airflow
- dbt Cloud for transformation orchestration

## Useful Commands

```bash
# Start services
make start

# Stop services
make stop

# Reset database (WARNING: deletes data)
make clean

# Run ingestion
make ingest

# Run dbt models
make dbt-run

# Run dbt tests
make dbt-test

# Access database shell
make db-shell

# View logs
make logs
```

## Sample Queries

### Monthly Revenue Trend
```sql
SELECT
    d.year,
    d.month_name,
    SUM(f.revenue_amount) as total_revenue,
    COUNT(DISTINCT f.unit_id) as unique_units
FROM marts.fact_revenue f
JOIN marts.dim_date d ON f.date_key = d.date_key
WHERE d.year = 2024
GROUP BY 1, 2
ORDER BY 1, d.month_number;
```

### Marketing ROI Analysis
```sql
SELECT
    c.campaign_name,
    SUM(m.spend_amount) as total_spend,
    SUM(m.conversions) as total_conversions,
    SUM(m.spend_amount) / NULLIF(SUM(m.conversions), 0) as cost_per_conversion
FROM marts.fact_marketing_spend m
JOIN marts.dim_campaign c ON m.campaign_key = c.campaign_key
WHERE c.is_current = true
GROUP BY 1
ORDER BY 4 ASC;
```

### Customer Lifetime Value
```sql
SELECT
    c.customer_id,
    c.full_name,
    c.source_channel,
    SUM(r.revenue_amount) as lifetime_value
FROM marts.dim_customer c
LEFT JOIN marts.fact_revenue r ON c.customer_id = r.customer_id
WHERE c.is_current = true
GROUP BY 1, 2, 3
ORDER BY 4 DESC NULLS LAST
LIMIT 20;
```

## Performance Benchmarks

With ~18K occupancy records and 735 revenue transactions:
- Full ingestion: < 10 seconds
- dbt staging layer: < 5 seconds
- dbt marts layer: < 8 seconds
- End-to-end pipeline: < 30 seconds

Incremental runs process only new data, typically < 3 seconds per layer.

## Future Enhancements

- [ ] Real-time streaming with Kafka/Kinesis
- [ ] Machine learning feature store
- [ ] Reverse ETL to operational systems
- [ ] Data catalog integration (Apache Atlas/DataHub)
- [ ] Column-level lineage tracking
- [ ] PII detection and masking
- [ ] Advanced analytics (cohort analysis, churn prediction)

## Troubleshooting

### Airflow won't start
```bash
# Check Docker memory allocation (needs 4GB+)
docker stats

# Restart services
make restart
```

### dbt models failing
```bash
# Check dbt logs
cat dbt/logs/dbt.log

# Compile model to see generated SQL
dbt compile --select model_name
```

### Database connection issues
```bash
# Test Postgres connectivity
make db-shell
```

## Contributing

This is a portfolio project demonstrating data engineering best practices. The codebase follows:
- PEP 8 for Python
- dbt best practices style guide
- Semantic versioning
- Conventional commits

## License

MIT License - feel free to use this as a learning resource or template for your own projects.

## Contact

Built by a senior data engineer specializing in analytics infrastructure, ELT pipelines, and dimensional modeling.

---

**Tech Stack Summary**: PostgreSQL • dbt • Airflow • Python • Docker • SQL • Star Schema • Medallion Architecture • SCD Type 2 • Incremental Loading • Data Quality Testing
