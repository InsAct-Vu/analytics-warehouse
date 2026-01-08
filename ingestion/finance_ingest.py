#!/usr/bin/env python3
"""
Finance Data Ingestion

Loads invoice and payment transaction data into the raw schema.
Both tables use incremental loading based on creation timestamps.
"""

import sys
from ingestion.config import config
from ingestion.incremental_loader import IncrementalLoader
from ingestion.utils import get_logger, create_table_if_not_exists


def main():
    """Execute finance data ingestion"""
    logger = get_logger(__name__)
    logger.info("=" * 60)
    logger.info("Finance Data Ingestion - Starting")
    logger.info("=" * 60)

    try:
        # Initialize database engine
        engine = config.get_engine()
        loader = IncrementalLoader(engine)

        # Ensure tables exist
        logger.info("Verifying table schemas...")
        create_table_if_not_exists(
            engine,
            'raw.raw_finance_invoices',
            '/opt/sql/raw/finance_tables.sql'
        )

        # Get table configurations
        finance_config = config.get_table_config()['finance']

        # Load invoices data (incremental)
        logger.info("\nLoading Finance Invoices...")
        invoices_config = finance_config['invoices']
        invoices_stats = loader.load(
            source_file=invoices_config['source_file'],
            target_table=invoices_config['target_table'],
            primary_key=invoices_config['primary_key'],
            timestamp_column=invoices_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Invoices load complete: {invoices_stats}")

        # Load payments data (incremental)
        logger.info("\nLoading Finance Payments...")
        payments_config = finance_config['payments']
        payments_stats = loader.load(
            source_file=payments_config['source_file'],
            target_table=payments_config['target_table'],
            primary_key=payments_config['primary_key'],
            timestamp_column=payments_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Payments load complete: {payments_stats}")

        logger.info("\n" + "=" * 60)
        logger.info("Finance Data Ingestion - Completed Successfully")
        logger.info("=" * 60)

        return 0

    except Exception as e:
        logger.error(f"Finance ingestion failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
