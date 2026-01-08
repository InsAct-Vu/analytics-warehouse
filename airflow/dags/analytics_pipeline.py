"""
Analytics Warehouse ELT Pipeline

Main orchestration DAG that executes the full data pipeline:
1. Ingestion: Load raw data from CSV sources
2. Staging: Clean and standardize via dbt
3. Snapshots: Track SCD Type 2 changes
4. Marts: Build dimensional model (facts and dimensions)
5. Tests: Validate data quality

Schedule: Daily at 2 AM UTC
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup


# Default arguments for all tasks
default_args = {
    'owner': 'analytics_team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(minutes=30),
}

# Python callable functions for ingestion tasks
def run_crm_ingestion(**context):
    """Execute CRM data ingestion"""
    import subprocess
    result = subprocess.run(
        ['python', '/opt/ingestion/crm_ingest.py'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise Exception(f"CRM ingestion failed: {result.stderr}")
    print(result.stdout)


def run_property_ingestion(**context):
    """Execute property data ingestion"""
    import subprocess
    result = subprocess.run(
        ['python', '/opt/ingestion/property_ingest.py'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise Exception(f"Property ingestion failed: {result.stderr}")
    print(result.stdout)


def run_marketing_ingestion(**context):
    """Execute marketing data ingestion"""
    import subprocess
    result = subprocess.run(
        ['python', '/opt/ingestion/marketing_ingest.py'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise Exception(f"Marketing ingestion failed: {result.stderr}")
    print(result.stdout)


def run_finance_ingestion(**context):
    """Execute finance data ingestion"""
    import subprocess
    result = subprocess.run(
        ['python', '/opt/ingestion/finance_ingest.py'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise Exception(f"Finance ingestion failed: {result.stderr}")
    print(result.stdout)


# Define the DAG
with DAG(
    'analytics_warehouse_etl',
    default_args=default_args,
    description='End-to-end analytics data warehouse ELT pipeline',
    schedule_interval='0 2 * * *',  # Daily at 2 AM UTC
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['analytics', 'etl', 'production'],
    max_active_runs=1,
) as dag:

    # =============================================================================
    # INGESTION LAYER - Load raw data from source systems
    # =============================================================================
    with TaskGroup('ingestion', tooltip='Load data into raw schema') as ingestion_group:

        ingest_crm = PythonOperator(
            task_id='ingest_crm',
            python_callable=run_crm_ingestion,
            doc_md="Load CRM leads and deals data with incremental logic"
        )

        ingest_property = PythonOperator(
            task_id='ingest_property',
            python_callable=run_property_ingestion,
            doc_md="Load property units, occupancy, and revenue data"
        )

        ingest_marketing = PythonOperator(
            task_id='ingest_marketing',
            python_callable=run_marketing_ingestion,
            doc_md="Load marketing campaign and ad performance data"
        )

        ingest_finance = PythonOperator(
            task_id='ingest_finance',
            python_callable=run_finance_ingestion,
            doc_md="Load invoice and payment transaction data"
        )

    # =============================================================================
    # DBT STAGING LAYER - Clean and standardize data
    # =============================================================================
    dbt_staging = BashOperator(
        task_id='dbt_staging',
        bash_command='cd /opt/dbt && dbt run --models staging --profiles-dir .',
        doc_md="Run dbt staging models to clean and standardize raw data"
    )

    dbt_test_staging = BashOperator(
        task_id='dbt_test_staging',
        bash_command='cd /opt/dbt && dbt test --models staging --profiles-dir .',
        doc_md="Test staging models for data quality"
    )

    # =============================================================================
    # DBT SNAPSHOTS - Track historical changes (SCD Type 2)
    # =============================================================================
    dbt_snapshots = BashOperator(
        task_id='dbt_snapshots',
        bash_command='cd /opt/dbt && dbt snapshot --profiles-dir .',
        doc_md="Capture SCD Type 2 snapshots for slowly changing dimensions"
    )

    # =============================================================================
    # DBT MARTS LAYER - Build dimensional model
    # =============================================================================
    with TaskGroup('dbt_marts', tooltip='Build dimensional model') as marts_group:

        dbt_dimensions = BashOperator(
            task_id='build_dimensions',
            bash_command='cd /opt/dbt && dbt run --models marts.core --profiles-dir .',
            doc_md="Build dimension tables (date, customer, property, campaign)"
        )

        dbt_facts = BashOperator(
            task_id='build_facts',
            bash_command='''
                cd /opt/dbt && dbt run --models \
                marts.finance \
                marts.operations \
                marts.marketing \
                marts.sales \
                --profiles-dir .
            ''',
            doc_md="Build fact tables (revenue, occupancy, marketing spend, sales pipeline)"
        )

        # Facts depend on dimensions
        dbt_dimensions >> dbt_facts

    # =============================================================================
    # DATA QUALITY - Test marts layer
    # =============================================================================
    dbt_test_marts = BashOperator(
        task_id='dbt_test_marts',
        bash_command='cd /opt/dbt && dbt test --models marts --profiles-dir .',
        doc_md="Comprehensive testing of dimensional model"
    )

    # =============================================================================
    # DOCUMENTATION - Generate data catalog
    # =============================================================================
    dbt_docs = BashOperator(
        task_id='dbt_generate_docs',
        bash_command='cd /opt/dbt && dbt docs generate --profiles-dir .',
        doc_md="Generate dbt documentation with data lineage"
    )

    # =============================================================================
    # SOURCE FRESHNESS - Monitor data timeliness
    # =============================================================================
    check_source_freshness = BashOperator(
        task_id='check_source_freshness',
        bash_command='cd /opt/dbt && dbt source freshness --profiles-dir .',
        doc_md="Verify source data is within freshness SLAs"
    )

    # =============================================================================
    # TASK DEPENDENCIES - Define execution order
    # =============================================================================

    # 1. Check source freshness first
    check_source_freshness

    # 2. Run ingestion in parallel
    check_source_freshness >> ingestion_group

    # 3. Build staging layer
    ingestion_group >> dbt_staging >> dbt_test_staging

    # 4. Run snapshots after staging
    dbt_test_staging >> dbt_snapshots

    # 5. Build marts (dimensions, then facts)
    dbt_snapshots >> marts_group

    # 6. Test marts layer
    marts_group >> dbt_test_marts

    # 7. Generate documentation
    dbt_test_marts >> dbt_docs


# DAG documentation
dag.doc_md = """
# Analytics Warehouse ELT Pipeline

This DAG orchestrates the complete data pipeline from raw ingestion through
to business-ready dimensional models.

## Architecture Layers

1. **Bronze (Raw)**: Immutable source data with minimal transformation
2. **Silver (Staging)**: Cleaned, standardized, and conformed data
3. **Gold (Marts)**: Business-ready dimensional model (facts and dimensions)

## Data Flow

```
CSV Sources → Ingestion (Python) → Raw Tables
    ↓
Staging Models (dbt) → Cleaned Data
    ↓
Snapshots (dbt) → SCD Type 2 Tracking
    ↓
Marts (dbt) → Dimensional Model
    ↓
BI Tools / Analytics
```

## Key Features

- **Incremental Loading**: Efficient processing of only new/changed data
- **SCD Type 2**: Historical tracking of dimensional changes
- **Data Quality**: Multi-layer testing strategy
- **Idempotency**: Safe to re-run without duplicates
- **Observability**: Comprehensive logging and metadata tracking

## Monitoring

- Source freshness checks ensure data is current
- dbt tests validate data quality at each layer
- Load metadata tracks ingestion statistics

## Recovery

If the pipeline fails:
1. Check Airflow task logs for the specific failure
2. Review dbt logs in target/run_results.json
3. Query raw.load_metadata for ingestion issues
4. Re-run failed tasks using Airflow UI

For full refresh: Set `full_refresh=True` in ingestion scripts
"""
