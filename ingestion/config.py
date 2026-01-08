"""
Configuration management for ingestion processes

Handles database connections and environment-specific settings.
"""

import os
from typing import Dict
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


class Config:
    """Configuration class for database connections and settings"""

    def __init__(self):
        self.db_host = os.getenv('POSTGRES_HOST', 'localhost')
        self.db_port = os.getenv('POSTGRES_PORT', '5432')
        self.db_name = os.getenv('POSTGRES_DB', 'analytics_warehouse')
        self.db_user = os.getenv('POSTGRES_USER', 'analytics_user')
        self.db_password = os.getenv('POSTGRES_PASSWORD', 'analytics_pass')
        self.environment = os.getenv('ENVIRONMENT', 'development')
        self.data_dir = os.getenv('DATA_DIR', '/opt/data')

    def get_connection_string(self) -> str:
        """
        Generate PostgreSQL connection string

        Returns:
            Database connection string in SQLAlchemy format
        """
        return (
            f"postgresql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    def get_engine(self) -> Engine:
        """
        Create SQLAlchemy engine for database operations

        Returns:
            Configured SQLAlchemy Engine instance
        """
        return create_engine(
            self.get_connection_string(),
            pool_pre_ping=True,  # Verify connections before using
            pool_size=5,
            max_overflow=10
        )

    def get_table_config(self) -> Dict[str, Dict[str, str]]:
        """
        Define source-to-target table mappings

        Returns:
            Dictionary mapping source systems to their table configurations
        """
        return {
            'crm': {
                'leads': {
                    'source_file': f'{self.data_dir}/crm/leads.csv',
                    'target_table': 'raw.raw_crm_leads',
                    'primary_key': 'lead_id',
                    'timestamp_column': 'updated_at'
                },
                'deals': {
                    'source_file': f'{self.data_dir}/crm/deals.csv',
                    'target_table': 'raw.raw_crm_deals',
                    'primary_key': 'deal_id',
                    'timestamp_column': 'updated_at'
                }
            },
            'property': {
                'units': {
                    'source_file': f'{self.data_dir}/property/units.csv',
                    'target_table': 'raw.raw_property_units',
                    'primary_key': 'unit_id',
                    'timestamp_column': None  # Full refresh for master data
                },
                'occupancy': {
                    'source_file': f'{self.data_dir}/property/occupancy.csv',
                    'target_table': 'raw.raw_property_occupancy',
                    'primary_key': 'occupancy_id',
                    'timestamp_column': 'date'
                },
                'revenue': {
                    'source_file': f'{self.data_dir}/property/revenue.csv',
                    'target_table': 'raw.raw_property_revenue',
                    'primary_key': 'revenue_id',
                    'timestamp_column': 'transaction_date'
                }
            },
            'marketing': {
                'google_ads': {
                    'source_file': f'{self.data_dir}/marketing/google_ads.csv',
                    'target_table': 'raw.raw_marketing_google_ads',
                    'primary_key': 'ad_id',
                    'timestamp_column': 'date'
                },
                'facebook_ads': {
                    'source_file': f'{self.data_dir}/marketing/facebook_ads.csv',
                    'target_table': 'raw.raw_marketing_facebook_ads',
                    'primary_key': 'ad_id',
                    'timestamp_column': 'date'
                },
                'campaigns': {
                    'source_file': f'{self.data_dir}/marketing/campaigns.csv',
                    'target_table': 'raw.raw_marketing_campaigns',
                    'primary_key': 'campaign_id',
                    'timestamp_column': 'updated_at'
                }
            },
            'finance': {
                'invoices': {
                    'source_file': f'{self.data_dir}/finance/invoices.csv',
                    'target_table': 'raw.raw_finance_invoices',
                    'primary_key': 'invoice_id',
                    'timestamp_column': 'created_at'
                },
                'payments': {
                    'source_file': f'{self.data_dir}/finance/payments.csv',
                    'target_table': 'raw.raw_finance_payments',
                    'primary_key': 'payment_id',
                    'timestamp_column': 'created_at'
                }
            }
        }


# Global config instance
config = Config()
