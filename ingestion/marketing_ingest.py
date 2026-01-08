#!/usr/bin/env python3
"""
Marketing Data Ingestion

Loads marketing campaign data from Google Ads and Facebook Ads platforms.
Campaign master data uses incremental loads, ad performance uses daily incremental.
"""

import sys
from ingestion.config import config
from ingestion.incremental_loader import IncrementalLoader
from ingestion.utils import get_logger, create_table_if_not_exists


def main():
    """Execute marketing data ingestion"""
    logger = get_logger(__name__)
    logger.info("=" * 60)
    logger.info("Marketing Data Ingestion - Starting")
    logger.info("=" * 60)

    try:
        # Initialize database engine
        engine = config.get_engine()
        loader = IncrementalLoader(engine)

        # Ensure tables exist
        logger.info("Verifying table schemas...")
        create_table_if_not_exists(
            engine,
            'raw.raw_marketing_campaigns',
            '/opt/sql/raw/marketing_tables.sql'
        )

        # Get table configurations
        marketing_config = config.get_table_config()['marketing']

        # Load campaigns data (incremental)
        logger.info("\nLoading Marketing Campaigns...")
        campaigns_config = marketing_config['campaigns']
        campaigns_stats = loader.load(
            source_file=campaigns_config['source_file'],
            target_table=campaigns_config['target_table'],
            primary_key=campaigns_config['primary_key'],
            timestamp_column=campaigns_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Campaigns load complete: {campaigns_stats}")

        # Load Google Ads data (incremental by date)
        logger.info("\nLoading Google Ads Performance...")
        google_config = marketing_config['google_ads']
        google_stats = loader.load(
            source_file=google_config['source_file'],
            target_table=google_config['target_table'],
            primary_key=google_config['primary_key'],
            timestamp_column=google_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Google Ads load complete: {google_stats}")

        # Load Facebook Ads data (incremental by date)
        logger.info("\nLoading Facebook Ads Performance...")
        facebook_config = marketing_config['facebook_ads']
        facebook_stats = loader.load(
            source_file=facebook_config['source_file'],
            target_table=facebook_config['target_table'],
            primary_key=facebook_config['primary_key'],
            timestamp_column=facebook_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Facebook Ads load complete: {facebook_stats}")

        logger.info("\n" + "=" * 60)
        logger.info("Marketing Data Ingestion - Completed Successfully")
        logger.info("=" * 60)

        return 0

    except Exception as e:
        logger.error(f"Marketing ingestion failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
