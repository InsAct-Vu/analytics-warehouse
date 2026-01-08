"""
Incremental Data Loader

Provides reusable framework for loading data with incremental logic.
Supports both full refresh and timestamp-based incremental loads.
"""

import pandas as pd
from datetime import datetime
from typing import Optional
from sqlalchemy.engine import Engine
from sqlalchemy import text

from ingestion.utils import (
    get_logger,
    read_csv_file,
    get_high_watermark,
    log_load_metadata,
    validate_dataframe
)


class IncrementalLoader:
    """
    Handles incremental data loading with watermark tracking

    This class implements the core ELT ingestion pattern:
    1. Read source data (CSV in this case)
    2. Determine incremental window using high watermark
    3. Upsert data to target table
    4. Track load metadata
    """

    def __init__(self, engine: Engine):
        """
        Initialize loader with database connection

        Args:
            engine: SQLAlchemy engine for database operations
        """
        self.engine = engine
        self.logger = get_logger(__name__)

    def load(
        self,
        source_file: str,
        target_table: str,
        primary_key: str,
        timestamp_column: Optional[str] = None,
        full_refresh: bool = False
    ) -> dict:
        """
        Load data from source to target with incremental logic

        Args:
            source_file: Path to source CSV file
            target_table: Fully qualified target table name
            primary_key: Primary key column for upsert logic
            timestamp_column: Column to use for incremental loading (None for full refresh)
            full_refresh: Force full table replacement

        Returns:
            Dictionary containing load statistics
        """
        start_time = datetime.now()
        load_stats = {
            'rows_inserted': 0,
            'rows_updated': 0,
            'rows_skipped': 0,
            'status': 'running'
        }

        try:
            # Read source data
            df = read_csv_file(source_file)
            self.logger.info(f"Loaded {len(df)} rows from {source_file}")

            if df.empty:
                self.logger.warning(f"No data in source file: {source_file}")
                load_stats['status'] = 'success'
                return load_stats

            # Add load timestamp
            df['_loaded_at'] = datetime.now()

            # Determine incremental window
            if not full_refresh and timestamp_column:
                high_watermark = get_high_watermark(self.engine, target_table, timestamp_column)

                if high_watermark:
                    # Filter to incremental data
                    df[timestamp_column] = pd.to_datetime(df[timestamp_column])
                    incremental_df = df[df[timestamp_column] > high_watermark]

                    load_stats['rows_skipped'] = len(df) - len(incremental_df)
                    df = incremental_df

                    self.logger.info(
                        f"Incremental load: {len(df)} new/updated rows "
                        f"after watermark {high_watermark}"
                    )

            if df.empty:
                self.logger.info("No new data to load after applying incremental filter")
                load_stats['status'] = 'success'
                return load_stats

            # Execute upsert
            if full_refresh:
                load_stats['rows_inserted'] = self._full_refresh_load(df, target_table)
            else:
                inserted, updated = self._upsert_load(df, target_table, primary_key)
                load_stats['rows_inserted'] = inserted
                load_stats['rows_updated'] = updated

            # Calculate load duration
            duration = (datetime.now() - start_time).total_seconds()

            # Log success metadata
            new_watermark = None
            if timestamp_column and not df.empty:
                new_watermark = pd.to_datetime(df[timestamp_column]).max()

            log_load_metadata(
                engine=self.engine,
                table_name=target_table,
                rows_inserted=load_stats['rows_inserted'],
                rows_updated=load_stats['rows_updated'],
                high_watermark=new_watermark,
                status='success',
                load_duration_seconds=int(duration)
            )

            load_stats['status'] = 'success'
            self.logger.info(
                f"Load complete for {target_table}: "
                f"{load_stats['rows_inserted']} inserted, "
                f"{load_stats['rows_updated']} updated in {duration:.2f}s"
            )

        except Exception as e:
            # Log failure metadata
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)

            log_load_metadata(
                engine=self.engine,
                table_name=target_table,
                rows_inserted=load_stats['rows_inserted'],
                rows_updated=load_stats['rows_updated'],
                high_watermark=None,
                status='failed',
                error_message=error_msg[:500],  # Truncate long errors
                load_duration_seconds=int(duration)
            )

            load_stats['status'] = 'failed'
            load_stats['error'] = error_msg
            self.logger.error(f"Load failed for {target_table}: {error_msg}")
            raise

        return load_stats

    def _full_refresh_load(self, df: pd.DataFrame, target_table: str) -> int:
        """
        Truncate target table and insert all data

        Args:
            df: DataFrame to load
            target_table: Target table name

        Returns:
            Number of rows inserted
        """
        self.logger.info(f"Performing full refresh for {target_table}")

        with self.engine.begin() as conn:
            # Truncate existing data
            conn.execute(text(f"TRUNCATE TABLE {target_table}"))
            self.logger.info(f"Truncated {target_table}")

            # Insert all data
            schema, table = target_table.split('.')
            df.to_sql(
                name=table,
                schema=schema,
                con=conn,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=1000
            )

        return len(df)

    def _upsert_load(self, df: pd.DataFrame, target_table: str, primary_key: str) -> tuple:
        """
        Upsert data: update existing rows, insert new ones

        This uses PostgreSQL's INSERT ... ON CONFLICT UPDATE pattern
        to handle both inserts and updates efficiently.

        Args:
            df: DataFrame to load
            target_table: Target table name
            primary_key: Primary key column for conflict detection

        Returns:
            Tuple of (rows_inserted, rows_updated)
        """
        self.logger.info(f"Performing upsert for {target_table} on key {primary_key}")

        schema, table = target_table.split('.')

        # Create temporary staging table
        staging_table = f"{table}_staging"

        with self.engine.begin() as conn:
            # Load to staging table (temporary)
            df.to_sql(
                name=staging_table,
                schema=schema,
                con=conn,
                if_exists='replace',
                index=False,
                method='multi',
                chunksize=1000
            )

            # Build upsert query
            columns = df.columns.tolist()
            columns_str = ', '.join(columns)
            staging_columns = ', '.join([f's.{col}' for col in columns])

            # Columns for UPDATE SET clause (exclude primary key)
            update_columns = [col for col in columns if col != primary_key]
            update_set = ', '.join([f"{col} = EXCLUDED.{col}" for col in update_columns])

            upsert_query = text(f"""
                INSERT INTO {target_table} ({columns_str})
                SELECT {columns_str}
                FROM {schema}.{staging_table}
                ON CONFLICT ({primary_key})
                DO UPDATE SET {update_set}
            """)

            # Execute upsert
            conn.execute(upsert_query)

            # Get insert/update counts (approximate)
            # In production, would use RETURNING clause for exact counts
            rows_inserted = len(df)  # Simplified for this implementation
            rows_updated = 0  # Would need more complex query to get exact count

            # Drop staging table
            conn.execute(text(f"DROP TABLE IF EXISTS {schema}.{staging_table}"))

        return rows_inserted, rows_updated
