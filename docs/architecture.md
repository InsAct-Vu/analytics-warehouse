# Analytics Warehouse - System Architecture

## Overview

This document describes the architectural decisions, design patterns, and rationale behind the analytics data warehouse implementation.

## Architecture Principles

### 1. Separation of Concerns
Each layer has a single responsibility:
- **Bronze (Raw)**: Preserve source data exactly as received
- **Silver (Staging)**: Clean and standardize for consistency
- **Gold (Marts)**: Transform into business-ready analytics models

### 2. Immutability
- Raw tables are append-only and never deleted
- Enables data replay and debugging
- Audit trail for compliance and troubleshooting

### 3. Incremental Processing
- Only process new/changed data using watermarks
- Reduces compute costs and processing time
- Scales efficiently as data volume grows

### 4. Idempotency
- Safe to re-run pipelines without creating duplicates
- Upsert logic in ingestion layer
- Incremental materialization in dbt

## Medallion Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      SOURCE SYSTEMS                      │
│    CRM  │  Property Ops  │  Marketing  │  Finance       │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│              BRONZE LAYER (raw schema)                   │
│  - Immutable source data                                 │
│  - Minimal transformation                                │
│  - Append-only tables                                    │
│  - Full audit trail                                      │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│            SILVER LAYER (staging schema)                 │
│  - Cleaned and standardized                              │
│  - Deduplicated                                          │
│  - Type conversions                                      │
│  - Business rule validation                              │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│              GOLD LAYER (marts schema)                   │
│  - Dimensional model (star schema)                       │
│  - Business metrics                                      │
│  - Aggregated views                                      │
│  - BI-ready                                              │
└─────────────────────────────────────────────────────────┘
```

## Technology Stack Rationale

### PostgreSQL (Local) → BigQuery (Production)

**Decision**: Use PostgreSQL for local development with BigQuery as production target

**Rationale**:
- PostgreSQL supports standard SQL, ensuring BigQuery compatibility
- No cloud costs for local development
- Fast iteration and testing
- BigQuery emulator is unstable and poorly maintained
- Migration path: simply swap connection strings

**Trade-offs**:
- Some BigQuery-specific functions require custom macros
- Different performance characteristics (acceptable for dev)

### dbt for Transformations

**Decision**: Use dbt Core for all SQL transformations

**Rationale**:
- SQL-based: data analysts can contribute without Python knowledge
- Version control: all transformations tracked in git
- Testing framework: built-in data quality validation
- Documentation: auto-generated data catalog
- Incremental materialization: efficient processing
- Modularity: reusable macros and models

**Trade-offs**:
- Learning curve for dbt syntax
- Python transformations require custom macros

### Apache Airflow for Orchestration

**Decision**: Use Airflow for workflow management

**Rationale**:
- Industry standard for data orchestration
- Programmatic DAG definition (Python)
- Rich UI for monitoring and debugging
- Retry logic and alerting built-in
- Task dependencies clearly defined
- Scales from local to cloud deployment

**Trade-offs**:
- Heavier weight than alternatives (Prefect, Dagster)
- Requires infrastructure management (Docker locally)

## Data Flow

### Ingestion Phase

```python
1. Read source data (CSV)
2. Get high watermark from target table
3. Filter to incremental data (timestamp > watermark)
4. Validate data quality
5. Upsert to raw table (INSERT ON CONFLICT UPDATE)
6. Log metadata (rows processed, duration, watermark)
```

**Key Pattern**: Timestamp-based watermarking
- Efficient: processes only new data
- Reliable: watermarks stored in target table
- Recoverable: can reset watermark for backfill

### Staging Phase (dbt)

```sql
1. Read from raw tables (sources)
2. Apply incremental filter if configured
3. Clean data (trim, case, normalize)
4. Add derived columns
5. Write to staging table
6. Run tests
```

**Key Pattern**: Incremental materialization
- `is_incremental()` macro for conditional logic
- `unique_key` for upsert behavior
- Tests run after materialization

### Marts Phase (dbt)

```sql
1. Build dimension tables from snapshots
2. Build fact tables joining to dimensions
3. Create aggregated metrics views
4. Run comprehensive tests
```

**Key Pattern**: Star schema with surrogate keys
- Dimension tables have surrogate keys
- Fact tables reference dimensions via foreign keys
- SCD Type 2 preserves history

## Dimensional Modeling

### Star Schema Design

**Fact Tables**:
- `fact_revenue`: Transaction grain (one row per transaction)
- `fact_occupancy`: Daily snapshot grain (one row per unit-day)
- `fact_marketing_spend`: Daily grain (one row per ad-day)
- `fact_sales_pipeline`: Deal-stage grain (one row per deal-stage change)

**Dimension Tables**:
- `dim_date`: Calendar dimension (SCD Type 0)
- `dim_customer`: Customer attributes (SCD Type 2)
- `dim_property`: Property attributes (SCD Type 2)
- `dim_campaign`: Campaign attributes (SCD Type 2)

### SCD Type 2 Implementation

Using dbt snapshots with timestamp strategy:

```sql
-- snapshot_customers.sql
{% snapshot snapshot_customers %}
{{
    config(
        target_schema='snapshots',
        unique_key='customer_id',
        strategy='timestamp',
        updated_at='updated_at'
    )
}}
SELECT * FROM {{ ref('stg_crm__leads') }}
{% endsnapshot %}
```

This automatically:
- Adds `dbt_valid_from` and `dbt_valid_to` columns
- Creates new row when data changes
- Marks previous row as historical
- Enables point-in-time queries

### Surrogate Keys

Generated using MD5 hashing:
```sql
md5(customer_id || '|' || dbt_valid_from) as customer_key
```

**Benefits**:
- Unique across SCD Type 2 versions
- Deterministic (same input = same key)
- Cross-database compatible

## Incremental Loading Strategy

### Watermark Tracking

Each raw table tracks its high watermark:
```sql
SELECT MAX(updated_at) FROM raw.raw_crm_leads;
```

New data is identified as:
```sql
WHERE updated_at > :high_watermark
```

### Load Metadata Table

```sql
CREATE TABLE raw.load_metadata (
    load_id SERIAL PRIMARY KEY,
    table_name VARCHAR(200),
    load_timestamp TIMESTAMP,
    rows_inserted INTEGER,
    rows_updated INTEGER,
    high_watermark TIMESTAMP,
    status VARCHAR(50),
    load_duration_seconds INTEGER
);
```

**Purpose**:
- Audit trail of all loads
- Debugging: identify load failures
- Monitoring: track processing times
- Data lineage: when was data loaded?

## Testing Strategy

### Layer 1: Source Tests
```yaml
sources:
  - name: crm
    tables:
      - name: raw_crm_leads
        freshness:
          warn_after: {count: 24, period: hour}
        columns:
          - name: lead_id
            tests: [unique, not_null]
```

### Layer 2: Staging Tests
```yaml
models:
  - name: stg_crm__leads
    columns:
      - name: lead_status
        tests:
          - accepted_values:
              values: ['new', 'contacted', 'qualified']
      - name: email
        tests:
          - not_null
```

### Layer 3: Mart Tests
```yaml
- name: fact_revenue
  tests:
    - dbt_utils.expression_is_true:
        expression: "revenue_amount >= 0"
    - relationships:
        to: ref('dim_date')
        field: date_key
```

### Layer 4: Custom Business Logic Tests
```sql
-- tests/singular/test_revenue_reconciliation.sql
-- Ensure staging and fact revenue totals match
SELECT COUNT(*)
FROM (
    SELECT SUM(amount) as staging_total
    FROM {{ ref('stg_property__revenue') }}
) s
CROSS JOIN (
    SELECT SUM(revenue_amount) as fact_total
    FROM {{ ref('fact_revenue') }}
) f
WHERE ABS(s.staging_total - f.fact_total) > 0.01
```

## Scalability Considerations

### Current (Local Development)
- PostgreSQL handles up to ~10M rows efficiently
- dbt runs complete in < 30 seconds
- Sufficient for development and testing

### Production (BigQuery)
- Partitioning on date columns for large facts
- Clustering on high-cardinality dimensions
- Incremental models prevent full table scans
- Materialized views for expensive aggregations

### Migration Path

1. **Code**: Already BigQuery-compatible SQL
2. **Data**: Export from Postgres, load to BigQuery
3. **Connections**: Update `profiles.yml`
4. **Orchestration**: Deploy Airflow to Cloud Composer
5. **Monitoring**: Add BigQuery query logging

## Monitoring & Observability

### Metrics to Track

**Pipeline Health**:
- DAG success rate
- Task duration trends
- Retry frequency

**Data Quality**:
- dbt test pass rate
- Row count changes (anomaly detection)
- Null rate trends

**Performance**:
- Ingestion time per table
- dbt model execution time
- Query performance (p95 latency)

### Alerting Strategy

**Critical** (page on-call):
- DAG failure
- Fact table reconciliation failure
- Source freshness > 48 hours

**Warning** (Slack notification):
- dbt test failure in staging
- Source freshness > 24 hours
- Load duration > 2x baseline

## Security Considerations

### Current Implementation
- Local development: no sensitive data
- PostgreSQL password in `.env` (gitignored)
- No production credentials in code

### Production Recommendations
- Service account authentication for BigQuery
- Secrets in cloud secret manager (AWS Secrets Manager, GCP Secret Manager)
- Row-level security for multi-tenant data
- Column-level encryption for PII
- Audit logging for all data access

## Cost Optimization

### BigQuery Best Practices
1. **Partitioning**: Partition fact tables by date
2. **Clustering**: Cluster on frequently filtered columns
3. **Incremental Models**: Avoid full table scans
4. **Query Optimization**: Select only needed columns
5. **Materialization**: Use views for small tables, tables for large

### Estimated BigQuery Costs (Hypothetical)

Assumptions:
- 1GB data scanned per query
- 1000 queries/month
- On-demand pricing ($5/TB)

Monthly cost: ~$5

With incremental loading and partitioning, most queries scan < 100MB:
Optimized monthly cost: < $1

## Future Architecture Enhancements

### Short-term
- Add more fact and dimension tables
- Implement data quality dashboards
- Add dbt exposures for BI tools

### Medium-term
- Reverse ETL (sync warehouse → operational systems)
- Real-time streaming layer (Kafka → BigQuery)
- Machine learning feature store

### Long-term
- Multi-region data replication
- Data mesh architecture (domain-oriented data products)
- Federated query layer (Trino/Presto)

## Conclusion

This architecture balances:
- **Simplicity**: Understandable by data analysts and engineers
- **Scalability**: Grows from local dev to cloud production
- **Quality**: Multi-layer testing ensures reliability
- **Cost**: Incremental processing minimizes compute
- **Maintainability**: Standard tools and patterns

The result is a production-ready analytics platform that demonstrates enterprise-grade data engineering practices.
