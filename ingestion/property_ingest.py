#!/usr/bin/env python3
"""
Property Data Ingestion

Loads property units, occupancy, and revenue data into the raw schema.
Units use full refresh (master data), while occupancy and revenue use incremental loads.
"""

import sys
from ingestion.config import config
from ingestion.incremental_loader import IncrementalLoader
from ingestion.utils import get_logger, create_table_if_not_exists


def main():
    """Execute property data ingestion"""
    logger = get_logger(__name__)
    logger.info("=" * 60)
    logger.info("Property Data Ingestion - Starting")
    logger.info("=" * 60)

    try:
        # Initialize database engine
        engine = config.get_engine()
        loader = IncrementalLoader(engine)

        # Ensure tables exist
        logger.info("Verifying table schemas...")
        create_table_if_not_exists(
            engine,
            'raw.raw_property_units',
            '/opt/sql/raw/property_tables.sql'
        )

        # Get table configurations
        property_config = config.get_table_config()['property']

        # Load units data (full refresh - master data)
        logger.info("\nLoading Property Units...")
        units_config = property_config['units']
        units_stats = loader.load(
            source_file=units_config['source_file'],
            target_table=units_config['target_table'],
            primary_key=units_config['primary_key'],
            timestamp_column=units_config['timestamp_column'],
            full_refresh=True  # Master data uses full refresh
        )
        logger.info(f"Units load complete: {units_stats}")

        # Load occupancy data (incremental by date)
        logger.info("\nLoading Property Occupancy...")
        occupancy_config = property_config['occupancy']
        occupancy_stats = loader.load(
            source_file=occupancy_config['source_file'],
            target_table=occupancy_config['target_table'],
            primary_key=occupancy_config['primary_key'],
            timestamp_column=occupancy_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Occupancy load complete: {occupancy_stats}")

        # Load revenue data (incremental by transaction date)
        logger.info("\nLoading Property Revenue...")
        revenue_config = property_config['revenue']
        revenue_stats = loader.load(
            source_file=revenue_config['source_file'],
            target_table=revenue_config['target_table'],
            primary_key=revenue_config['primary_key'],
            timestamp_column=revenue_config['timestamp_column'],
            full_refresh=False
        )
        logger.info(f"Revenue load complete: {revenue_stats}")

        logger.info("\n" + "=" * 60)
        logger.info("Property Data Ingestion - Completed Successfully")
        logger.info("=" * 60)

        return 0

    except Exception as e:
        logger.error(f"Property ingestion failed: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
