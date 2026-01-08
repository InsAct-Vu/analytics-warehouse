-- CRM System Raw Tables
-- These tables store unmodified data from the CRM system

CREATE TABLE IF NOT EXISTS raw.raw_crm_leads (
    lead_id VARCHAR(50) PRIMARY KEY,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(200),
    phone VARCHAR(20),
    source_channel VARCHAR(50),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    lead_status VARCHAR(50),
    assigned_to_user_id VARCHAR(50),
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_crm_leads_updated_at ON raw.raw_crm_leads(updated_at DESC);
CREATE INDEX idx_raw_crm_leads_status ON raw.raw_crm_leads(lead_status);

CREATE TABLE IF NOT EXISTS raw.raw_crm_deals (
    deal_id VARCHAR(50) PRIMARY KEY,
    lead_id VARCHAR(50),
    deal_name VARCHAR(200),
    deal_value DECIMAL(12,2),
    probability DECIMAL(5,2),
    stage VARCHAR(50),
    expected_close_date DATE,
    actual_close_date DATE,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_crm_deals_updated_at ON raw.raw_crm_deals(updated_at DESC);
CREATE INDEX idx_raw_crm_deals_lead_id ON raw.raw_crm_deals(lead_id);
CREATE INDEX idx_raw_crm_deals_stage ON raw.raw_crm_deals(stage);

CREATE TABLE IF NOT EXISTS raw.raw_crm_pipeline_stages (
    stage_id VARCHAR(50) PRIMARY KEY,
    stage_name VARCHAR(100) NOT NULL,
    stage_order INTEGER NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.raw_crm_leads IS 'Raw CRM leads data - prospect contact information';
COMMENT ON TABLE raw.raw_crm_deals IS 'Raw CRM deals data - sales opportunities and pipeline';
COMMENT ON TABLE raw.raw_crm_pipeline_stages IS 'CRM pipeline stage definitions';
