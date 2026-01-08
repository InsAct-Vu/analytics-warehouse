-- Analytics Warehouse Schema Initialization
-- This script creates the foundational schemas for the medallion architecture

-- Bronze Layer: Raw data from source systems
CREATE SCHEMA IF NOT EXISTS raw;

-- Silver Layer: Cleaned and standardized data
CREATE SCHEMA IF NOT EXISTS staging;

-- Gold Layer: Business-ready analytics models
CREATE SCHEMA IF NOT EXISTS marts;

-- Snapshots: SCD Type 2 historical tracking
CREATE SCHEMA IF NOT EXISTS snapshots;

-- Create load metadata tracking table
CREATE TABLE IF NOT EXISTS raw.load_metadata (
    load_id SERIAL PRIMARY KEY,
    table_name VARCHAR(200) NOT NULL,
    load_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    rows_inserted INTEGER DEFAULT 0,
    rows_updated INTEGER DEFAULT 0,
    high_watermark TIMESTAMP,
    status VARCHAR(50) NOT NULL DEFAULT 'running',
    error_message TEXT,
    load_duration_seconds INTEGER,
    CONSTRAINT valid_status CHECK (status IN ('running', 'success', 'failed'))
);

CREATE INDEX idx_load_metadata_table_name ON raw.load_metadata(table_name);
CREATE INDEX idx_load_metadata_timestamp ON raw.load_metadata(load_timestamp DESC);

-- Create a helper function for generating surrogate keys
CREATE OR REPLACE FUNCTION generate_surrogate_key(input_text TEXT)
RETURNS TEXT AS $$
BEGIN
    RETURN MD5(input_text);
END;
$$ LANGUAGE plpgsql IMMUTABLE;

COMMENT ON SCHEMA raw IS 'Bronze layer - raw data from source systems, minimal transformation';
COMMENT ON SCHEMA staging IS 'Silver layer - cleaned and standardized data ready for analytics';
COMMENT ON SCHEMA marts IS 'Gold layer - business-ready fact tables, dimensions, and analytics views';
COMMENT ON SCHEMA snapshots IS 'SCD Type 2 snapshots for tracking historical changes';
COMMENT ON TABLE raw.load_metadata IS 'Metadata tracking for incremental loads and data lineage';
