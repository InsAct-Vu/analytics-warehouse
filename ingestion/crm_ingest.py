#!/usr/bin/env python3
"""
CRM Data Ingestion

Loads CRM leads and deals data into the raw schema.
Supports incremental loading based on updated_at timestamps.
"""

import sys
from ingestion.config import config
from ingestion.incremental_loader import IncrementalLoader
from ingestion.utils import get_logger, create_table_if_not_exists


def main():
    """Execute CRM data ingestion"""
    logger = get_logger(__name__)
    logger.info("=" * 60)
    logger.info("CRM Data Ingestion - Starting")
    logger.info("=" * 60)

    try:
        # Initialize database engine
        engine = config.get_engine()
        loader = IncrementalLoader(engine)

        # Ensure tables exist
        logger.info("Verifying table schemas...")
        create_table_if_not_exists(
            engine,
            'raw.raw_crm_leads',
            '/opt/sql/raw/crm_tables.sql'
        )

        # Get table configurations
        crm_config = config.get_table_config()['crm']

        # Load leads data (incremental)
        logger.info("\nLoading CRM Leads...")
        leads_config = crm_config['leads']
        leads_stats = loader.load(
            source_file=leads_config['source_file'],
            target_table=leads_config['target_table'],
            primary_key=leads_config['primary_key'],
            timestamp_column=leads_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Leads load complete: {leads_stats}")

        # Load deals data (incremental)
        logger.info("\nLoading CRM Deals...")
        deals_config = crm_config['deals']
        deals_stats = loader.load(
            source_file=deals_config['source_file'],
            target_table=deals_config['target_table'],
            primary_key=deals_config['primary_key'],
            timestamp_column=deals_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Deals load complete: {deals_stats}")

        logger.info("\n" + "=" * 60)
        logger.info("CRM Data Ingestion - Completed Successfully")
        logger.info("=" * 60)

        return 0

    except Exception as e:
        logger.error(f"CRM ingestion failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
