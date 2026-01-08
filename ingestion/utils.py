"""
Utility functions for ingestion processes

Provides common functionality for logging, data validation, and database operations.
"""

import logging
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import text
from sqlalchemy.engine import Engine


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def get_logger(name: str) -> logging.Logger:
    """
    Create a configured logger instance

    Args:
        name: Logger name (typically __name__ of calling module)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


def read_csv_file(file_path: str) -> pd.DataFrame:
    """
    Read CSV file into pandas DataFrame with error handling

    Args:
        file_path: Path to CSV file

    Returns:
        DataFrame containing CSV data

    Raises:
        FileNotFoundError: If CSV file doesn't exist
        ValueError: If CSV parsing fails
    """
    logger = get_logger(__name__)

    try:
        logger.info(f"Reading CSV file: {file_path}")
        df = pd.read_csv(file_path)
        logger.info(f"Successfully read {len(df)} rows from {file_path}")
        return df
    except FileNotFoundError:
        logger.error(f"CSV file not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Error reading CSV file {file_path}: {str(e)}")
        raise ValueError(f"Failed to parse CSV: {str(e)}")


def get_high_watermark(
    engine: Engine,
    table_name: str,
    timestamp_column: str
) -> Optional[datetime]:
    """
    Retrieve the maximum timestamp from a table (high watermark)

    This is used for incremental loading to identify new/updated records.

    Args:
        engine: SQLAlchemy engine
        table_name: Fully qualified table name (schema.table)
        timestamp_column: Column to check for maximum value

    Returns:
        Maximum timestamp value or None if table is empty
    """
    logger = get_logger(__name__)

    query = text(f"""
        SELECT MAX({timestamp_column}) as max_timestamp
        FROM {table_name}
    """)

    try:
        with engine.connect() as conn:
            result = conn.execute(query).fetchone()
            max_timestamp = result[0] if result else None

            if max_timestamp:
                logger.info(f"High watermark for {table_name}.{timestamp_column}: {max_timestamp}")
            else:
                logger.info(f"No existing data in {table_name}, full load will be performed")

            return max_timestamp
    except Exception as e:
        logger.warning(f"Could not retrieve high watermark for {table_name}: {str(e)}")
        return None


def log_load_metadata(
    engine: Engine,
    table_name: str,
    rows_inserted: int,
    rows_updated: int,
    high_watermark: Optional[datetime],
    status: str,
    error_message: Optional[str] = None,
    load_duration_seconds: Optional[int] = None
) -> None:
    """
    Log ingestion metadata to tracking table

    Args:
        engine: SQLAlchemy engine
        table_name: Target table name
        rows_inserted: Number of rows inserted
        rows_updated: Number of rows updated
        high_watermark: New high watermark timestamp
        status: Load status (success, failed, running)
        error_message: Error message if load failed
        load_duration_seconds: Duration of load in seconds
    """
    logger = get_logger(__name__)

    query = text("""
        INSERT INTO raw.load_metadata (
            table_name,
            load_timestamp,
            rows_inserted,
            rows_updated,
            high_watermark,
            status,
            error_message,
            load_duration_seconds
        ) VALUES (
            :table_name,
            :load_timestamp,
            :rows_inserted,
            :rows_updated,
            :high_watermark,
            :status,
            :error_message,
            :load_duration_seconds
        )
    """)

    try:
        with engine.begin() as conn:
            conn.execute(query, {
                'table_name': table_name,
                'load_timestamp': datetime.now(),
                'rows_inserted': rows_inserted,
                'rows_updated': rows_updated,
                'high_watermark': high_watermark,
                'status': status,
                'error_message': error_message,
                'load_duration_seconds': load_duration_seconds
            })
        logger.info(f"Logged metadata for {table_name}: {rows_inserted} inserted, {rows_updated} updated")
    except Exception as e:
        logger.error(f"Failed to log metadata for {table_name}: {str(e)}")


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: list,
    primary_key: str
) -> None:
    """
    Validate DataFrame structure and data quality

    Args:
        df: DataFrame to validate
        required_columns: List of required column names
        primary_key: Primary key column name

    Raises:
        ValueError: If validation fails
    """
    logger = get_logger(__name__)

    # Check for required columns
    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    # Check for duplicate primary keys
    if df[primary_key].duplicated().any():
        num_dupes = df[primary_key].duplicated().sum()
        logger.warning(f"Found {num_dupes} duplicate {primary_key} values")

    # Check for null primary keys
    if df[primary_key].isnull().any():
        raise ValueError(f"Found null values in primary key column: {primary_key}")

    logger.info(f"DataFrame validation passed: {len(df)} rows, {len(df.columns)} columns")


def create_table_if_not_exists(
    engine: Engine,
    table_name: str,
    ddl_file: str
) -> None:
    """
    Execute DDL script to create table if it doesn't exist

    Args:
        engine: SQLAlchemy engine
        table_name: Table name to check
        ddl_file: Path to SQL DDL file
    """
    logger = get_logger(__name__)

    try:
        with open(ddl_file, 'r') as f:
            ddl_sql = f.read()

        with engine.begin() as conn:
            conn.execute(text(ddl_sql))

        logger.info(f"Executed DDL for {table_name}")
    except Exception as e:
        logger.error(f"Failed to execute DDL for {table_name}: {str(e)}")
        raise
