-- Property/Operations System Raw Tables
-- These tables store property units, occupancy, and revenue data

CREATE TABLE IF NOT EXISTS raw.raw_property_units (
    unit_id VARCHAR(50) PRIMARY KEY,
    property_name VARCHAR(200),
    unit_number VARCHAR(50),
    unit_type VARCHAR(50),
    square_feet INTEGER,
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),
    acquisition_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_property_units_city_state ON raw.raw_property_units(city, state);
CREATE INDEX idx_raw_property_units_type ON raw.raw_property_units(unit_type);

CREATE TABLE IF NOT EXISTS raw.raw_property_occupancy (
    occupancy_id VARCHAR(50) PRIMARY KEY,
    unit_id VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    is_occupied BOOLEAN NOT NULL,
    tenant_id VARCHAR(50),
    lease_start_date DATE,
    lease_end_date DATE,
    monthly_rent DECIMAL(10,2),
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_property_occupancy_date ON raw.raw_property_occupancy(date DESC);
CREATE INDEX idx_raw_property_occupancy_unit_id ON raw.raw_property_occupancy(unit_id);
CREATE INDEX idx_raw_property_occupancy_unit_date ON raw.raw_property_occupancy(unit_id, date);

CREATE TABLE IF NOT EXISTS raw.raw_property_revenue (
    revenue_id VARCHAR(50) PRIMARY KEY,
    unit_id VARCHAR(50) NOT NULL,
    transaction_date DATE NOT NULL,
    revenue_type VARCHAR(50) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_method VARCHAR(50),
    invoice_id VARCHAR(50),
    _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_property_revenue_date ON raw.raw_property_revenue(transaction_date DESC);
CREATE INDEX idx_raw_property_revenue_unit_id ON raw.raw_property_revenue(unit_id);
CREATE INDEX idx_raw_property_revenue_type ON raw.raw_property_revenue(revenue_type);

COMMENT ON TABLE raw.raw_property_units IS 'Property unit master data - physical units and their attributes';
COMMENT ON TABLE raw.raw_property_occupancy IS 'Daily occupancy records for each property unit';
COMMENT ON TABLE raw.raw_property_revenue IS 'Transaction-level revenue from property operations';
