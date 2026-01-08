-- Marketing Platform Raw Tables
-- These tables store advertising campaign performance data from multiple platforms

CREATE TABLE IF NOT EXISTS raw.raw_marketing_google_ads (
    ad_id VARCHAR(50) PRIMARY KEY,
    campaign_id VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    impressions INTEGER DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    spend DECIMAL(10,2) DEFAULT 0,
    conversions INTEGER DEFAULT 0,
    campaign_name VARCHAR(200),
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_marketing_google_ads_date ON raw.raw_marketing_google_ads(date DESC);
CREATE INDEX idx_raw_marketing_google_ads_campaign ON raw.raw_marketing_google_ads(campaign_id);

CREATE TABLE IF NOT EXISTS raw.raw_marketing_facebook_ads (
    ad_id VARCHAR(50) PRIMARY KEY,
    campaign_id VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    impressions INTEGER DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    spend DECIMAL(10,2) DEFAULT 0,
    conversions INTEGER DEFAULT 0,
    campaign_name VARCHAR(200),
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_marketing_facebook_ads_date ON raw.raw_marketing_facebook_ads(date DESC);
CREATE INDEX idx_raw_marketing_facebook_ads_campaign ON raw.raw_marketing_facebook_ads(campaign_id);

CREATE TABLE IF NOT EXISTS raw.raw_marketing_campaigns (
    campaign_id VARCHAR(50) PRIMARY KEY,
    campaign_name VARCHAR(200) NOT NULL,
    platform VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    budget DECIMAL(12,2),
    objective VARCHAR(100),
    updated_at TIMESTAMP NOT NULL,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_marketing_campaigns_platform ON raw.raw_marketing_campaigns(platform);
CREATE INDEX idx_raw_marketing_campaigns_dates ON raw.raw_marketing_campaigns(start_date, end_date);

COMMENT ON TABLE raw.raw_marketing_google_ads IS 'Daily Google Ads performance metrics';
COMMENT ON TABLE raw.raw_marketing_facebook_ads IS 'Daily Facebook Ads performance metrics';
COMMENT ON TABLE raw.raw_marketing_campaigns IS 'Marketing campaign master data across all platforms';
