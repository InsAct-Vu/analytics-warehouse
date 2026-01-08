# Data Dictionary

This document provides a comprehensive catalog of all data tables, columns, and business definitions in the analytics warehouse.

## Schema Organization

- **raw**: Bronze layer - immutable source data
- **staging**: Silver layer - cleaned and standardized data
- **marts**: Gold layer - business-ready dimensional model
- **snapshots**: SCD Type 2 historical tracking

---

## Raw Layer (Bronze)

### raw_crm_leads

CRM leads - prospect contact information

| Column | Type | Description | Business Rules |
|--------|------|-------------|----------------|
| `lead_id` | VARCHAR(50) | Unique lead identifier (PK) | Format: LEAD-##### |
| `first_name` | VARCHAR(100) | Lead first name | - |
| `last_name` | VARCHAR(100) | Lead last name | - |
| `email` | VARCHAR(200) | Contact email | Must be unique |
| `phone` | VARCHAR(20) | Contact phone number | - |
| `source_channel` | VARCHAR(50) | Lead acquisition source | Values: organic, paid_search, referral, social |
| `created_at` | TIMESTAMP | Record creation time | Not null |
| `updated_at` | TIMESTAMP | Last update time | Used for incremental loads |
| `lead_status` | VARCHAR(50) | Current lead status | Values: new, contacted, qualified, unqualified |
| `assigned_to_user_id` | VARCHAR(50) | Assigned sales rep | Format: USER-### |
| `_loaded_at` | TIMESTAMP | When data was loaded to warehouse | Auto-populated |

**Refresh Schedule**: Incremental daily
**Source System**: CRM Platform
**Volume**: ~100 leads, growing ~10/day

### raw_crm_deals

CRM deals - sales opportunities

| Column | Type | Description | Business Rules |
|--------|------|-------------|----------------|
| `deal_id` | VARCHAR(50) | Unique deal identifier (PK) | Format: DEAL-##### |
| `lead_id` | VARCHAR(50) | Associated lead (FK) | References raw_crm_leads |
| `deal_name` | VARCHAR(200) | Deal description | - |
| `deal_value` | DECIMAL(12,2) | Monetary value | Must be >= 0 |
| `probability` | DECIMAL(5,2) | Win probability (0-1) | Range: 0.0 to 1.0 |
| `stage` | VARCHAR(50) | Current pipeline stage | Values: prospecting, qualification, proposal, negotiation, closed_won, closed_lost |
| `expected_close_date` | DATE | Expected close date | - |
| `actual_close_date` | DATE | Actual close date | Populated only for closed deals |
| `created_at` | TIMESTAMP | Deal creation time | Not null |
| `updated_at` | TIMESTAMP | Last update time | Used for incremental loads |

**Refresh Schedule**: Incremental daily
**Source System**: CRM Platform
**Volume**: ~75 deals

### raw_property_units

Property unit master data

| Column | Type | Description | Business Rules |
|--------|------|-------------|----------------|
| `unit_id` | VARCHAR(50) | Unique unit identifier (PK) | Format: UNIT-#### |
| `property_name` | VARCHAR(200) | Property name | - |
| `unit_number` | VARCHAR(50) | Unit/apartment number | - |
| `unit_type` | VARCHAR(50) | Type of unit | Values: studio, 1bed, 2bed, 3bed |
| `square_feet` | INTEGER | Unit size | Must be > 0 |
| `city` | VARCHAR(100) | City location | - |
| `state` | VARCHAR(2) | State abbreviation | US states only |
| `zip_code` | VARCHAR(10) | Postal code | - |
| `acquisition_date` | DATE | When property was acquired | - |
| `is_active` | BOOLEAN | Whether unit is active | Default: true |

**Refresh Schedule**: Full refresh daily
**Source System**: Property Management System
**Volume**: 50 units

### raw_property_revenue

Revenue transactions from property operations

| Column | Type | Description | Business Rules |
|--------|------|-------------|----------------|
| `revenue_id` | VARCHAR(50) | Unique transaction ID (PK) | Format: REV-###### |
| `unit_id` | VARCHAR(50) | Associated property unit (FK) | References raw_property_units |
| `transaction_date` | DATE | Transaction date | Not null |
| `revenue_type` | VARCHAR(50) | Type of revenue | Values: rent, late_fee, maintenance, other |
| `amount` | DECIMAL(10,2) | Revenue amount | Must be >= 0 |
| `payment_method` | VARCHAR(50) | Payment method | Values: ach, credit_card, check, wire |
| `invoice_id` | VARCHAR(50) | Associated invoice | - |

**Refresh Schedule**: Incremental daily
**Source System**: Property Management System
**Volume**: ~735 transactions, growing ~25/day

---

## Staging Layer (Silver)

### stg_crm__leads

Cleaned and standardized CRM leads

**Transformations Applied**:
- Email standardized to lowercase
- Phone normalized (digits only)
- Names trimmed and uppercased
- Derived `full_name` column
- Added `is_qualified` flag

| Column | Type | Description |
|--------|------|-------------|
| `lead_id` | VARCHAR(50) | Unique identifier |
| `first_name` | VARCHAR(100) | Standardized first name (UPPERCASE) |
| `last_name` | VARCHAR(100) | Standardized last name (UPPERCASE) |
| `full_name` | VARCHAR(200) | Concatenated full name |
| `email` | VARCHAR(200) | Lowercase email |
| `phone_normalized` | VARCHAR(20) | Digits-only phone |
| `phone_raw` | VARCHAR(20) | Original phone with formatting |
| `source_channel` | VARCHAR(50) | Lead source |
| `lead_status` | VARCHAR(50) | Current status |
| `is_active` | BOOLEAN | True if status is contacted or qualified |
| `is_qualified` | BOOLEAN | True if status is qualified |
| `created_at` | TIMESTAMP | Creation timestamp |
| `updated_at` | TIMESTAMP | Last update timestamp |
| `dbt_loaded_at` | TIMESTAMP | When loaded by dbt |

**Grain**: One row per lead
**Refresh**: Incremental

### stg_crm__deals

Cleaned CRM deals with calculated metrics

**Transformations Applied**:
- Calculated `weighted_value` (value × probability)
- Calculated `deal_age_days`
- Added status flags (is_won, is_lost, is_active)

| Column | Type | Description |
|--------|------|-------------|
| `deal_id` | VARCHAR(50) | Unique identifier |
| `lead_id` | VARCHAR(50) | Associated lead |
| `deal_name` | VARCHAR(200) | Deal description |
| `deal_value` | DECIMAL(12,2) | Deal value |
| `probability` | DECIMAL(5,2) | Win probability |
| `weighted_value` | DECIMAL(12,2) | Value × probability |
| `stage` | VARCHAR(50) | Pipeline stage |
| `days_in_pipeline` | INTEGER | Days since creation |
| `deal_age_days` | INTEGER | Days from creation to close (or current) |
| `is_won` | BOOLEAN | True if closed_won |
| `is_lost` | BOOLEAN | True if closed_lost |
| `is_active` | BOOLEAN | True if not closed |
| `expected_close_date` | DATE | Expected close |
| `actual_close_date` | DATE | Actual close (if closed) |

**Grain**: One row per deal
**Refresh**: Incremental

---

## Marts Layer (Gold)

### dim_date

Calendar dimension table (SCD Type 0)

| Column | Type | Description |
|--------|------|-------------|
| `date_key` | INTEGER | Surrogate key (YYYYMMDD format) PK |
| `date_actual` | DATE | Actual calendar date |
| `day_of_month` | INTEGER | Day number (1-31) |
| `day_of_year` | INTEGER | Day of year (1-366) |
| `day_of_week` | INTEGER | Day of week (0=Sunday, 6=Saturday) |
| `day_name` | VARCHAR(10) | Full day name (Monday, etc.) |
| `week_of_year` | INTEGER | Week number (1-53) |
| `month_number` | INTEGER | Month number (1-12) |
| `month_name` | VARCHAR(10) | Full month name |
| `quarter` | INTEGER | Quarter number (1-4) |
| `year` | INTEGER | Year |
| `fiscal_year` | INTEGER | Fiscal year |
| `fiscal_quarter` | INTEGER | Fiscal quarter |
| `is_weekend` | BOOLEAN | True if Saturday or Sunday |
| `is_holiday` | BOOLEAN | True if company holiday |
| `is_current_month` | BOOLEAN | True if in current month |
| `is_current_year` | BOOLEAN | True if in current year |

**Grain**: One row per calendar day
**Date Range**: 2020-01-01 to 2030-12-31
**Refresh**: Static (full refresh if date range changes)

### dim_customer (SCD Type 2)

Customer dimension with historical tracking

| Column | Type | Description |
|--------|------|-------------|
| `customer_key` | VARCHAR(32) | Surrogate key (MD5 hash) PK |
| `customer_id` | VARCHAR(50) | Natural key (lead_id) |
| `first_name` | VARCHAR(100) | Customer first name |
| `last_name` | VARCHAR(100) | Customer last name |
| `full_name` | VARCHAR(200) | Full name |
| `email` | VARCHAR(200) | Email address |
| `phone_normalized` | VARCHAR(20) | Normalized phone |
| `source_channel` | VARCHAR(50) | Acquisition source |
| `lead_status` | VARCHAR(50) | Current status |
| `valid_from` | TIMESTAMP | Start of validity period |
| `valid_to` | TIMESTAMP | End of validity (NULL = current) |
| `is_current` | BOOLEAN | True if current version |
| `dbt_updated_at` | TIMESTAMP | Last dbt update |

**Grain**: One row per customer per validity period
**SCD Type**: Type 2 (preserves history)
**Refresh**: Snapshot daily, dimension rebuilt

**Usage Example**:
```sql
-- Get current customer record
WHERE is_current = TRUE

-- Get customer as of specific date
WHERE date BETWEEN valid_from AND COALESCE(valid_to, '9999-12-31')
```

### fact_revenue

Revenue transaction fact table

| Column | Type | Description |
|--------|------|-------------|
| `revenue_key` | VARCHAR(32) | Surrogate fact key PK |
| `date_key` | INTEGER | Date dimension FK |
| `property_key` | VARCHAR(32) | Property dimension FK |
| `revenue_id` | VARCHAR(50) | Natural transaction ID |
| `unit_id` | VARCHAR(50) | Unit ID (degenerate dimension) |
| `revenue_type` | VARCHAR(50) | Type (degenerate dimension) |
| `payment_method` | VARCHAR(50) | Payment method (degenerate dimension) |
| `invoice_id` | VARCHAR(50) | Invoice reference |
| `revenue_amount` | DECIMAL(12,2) | **Additive Measure** - revenue |
| `transaction_date` | DATE | Transaction date |
| `source_system` | VARCHAR(50) | Source system identifier |
| `dbt_updated_at` | TIMESTAMP | dbt processing time |

**Grain**: One row per revenue transaction
**Fact Type**: Transaction fact
**Measures**: revenue_amount (fully additive)
**Refresh**: Incremental daily

**Common Queries**:
```sql
-- Monthly revenue
SELECT d.year, d.month_name, SUM(revenue_amount)
FROM fact_revenue f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY 1, 2;

-- Revenue by property
SELECT p.property_name, SUM(revenue_amount)
FROM fact_revenue f
JOIN dim_property p ON f.property_key = p.property_key
GROUP BY 1;
```

---

## Data Quality Rules

### Source Layer Checks
- **Uniqueness**: All primary keys must be unique
- **Freshness**: Data should be < 48 hours old
- **Completeness**: Key columns cannot be null

### Staging Layer Checks
- **Referential Integrity**: Foreign keys must exist in parent tables
- **Accepted Values**: Categorical columns must have valid values
- **Business Rules**: Amounts must be non-negative, dates must be logical

### Marts Layer Checks
- **Reconciliation**: Sum of staging = sum of fact
- **Referential Integrity**: All dimension foreign keys must exist
- **Grain Validation**: No duplicate rows at defined grain

---

## Metric Definitions

### Revenue Metrics
- **Total Revenue**: `SUM(revenue_amount)`
- **Average Transaction**: `AVG(revenue_amount)`
- **Revenue per Unit**: `SUM(revenue_amount) / COUNT(DISTINCT unit_id)`

### Occupancy Metrics
- **Occupancy Rate**: `SUM(occupied_days) / SUM(total_unit_days)`
- **Average Rent**: `AVG(monthly_rent WHERE is_occupied = true)`

### Marketing Metrics
- **CTR (Click-Through Rate)**: `clicks / impressions`
- **CPC (Cost Per Click)**: `spend / clicks`
- **Conversion Rate**: `conversions / clicks`

### Sales Metrics
- **Win Rate**: `COUNT(is_won) / COUNT(is_closed)`
- **Average Deal Size**: `AVG(deal_value WHERE is_won = true)`
- **Pipeline Value**: `SUM(weighted_value WHERE is_active = true)`

---

## Change Log

| Date | Change | Author |
|------|--------|--------|
| 2024-01-01 | Initial data model created | Data Engineering Team |
| 2024-01-08 | Added SCD Type 2 for customer dimension | Data Engineering Team |

---

## Glossary

**SCD Type 2**: Slowly Changing Dimension Type 2 - preserves full history of changes
**Grain**: The level of detail in a fact table (e.g., one row per transaction)
**Surrogate Key**: System-generated unique identifier (vs. natural business key)
**Additive Measure**: Can be summed across all dimensions
**Degenerate Dimension**: Dimensional attribute stored directly in fact table
