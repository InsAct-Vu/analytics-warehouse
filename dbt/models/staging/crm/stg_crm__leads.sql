{{
    config(
        materialized='incremental',
        unique_key='lead_id',
        on_schema_change='fail'
    )
}}

/*
  Staging model for CRM leads

  Transformations:
  - Standardize email to lowercase
  - Normalize phone numbers (remove special characters)
  - Trim and uppercase name fields
  - Add derived fields for full name
*/

with source as (
    select * from {{ source('crm', 'raw_crm_leads') }}

    {% if is_incremental() %}
        -- Incremental load: only process new or updated records
        where updated_at > (select max(updated_at) from {{ this }})
    {% endif %}
),

cleaned as (
    select
        -- Primary key
        lead_id,

        -- Name fields (cleaned and standardized)
        trim(upper(first_name)) as first_name,
        trim(upper(last_name)) as last_name,
        trim(upper(first_name)) || ' ' || trim(upper(last_name)) as full_name,

        -- Contact information (standardized)
        lower(trim(email)) as email,
        regexp_replace(phone, '[^0-9]', '', 'g') as phone_normalized,
        phone as phone_raw,

        -- Business attributes
        source_channel,
        lead_status,
        assigned_to_user_id,

        -- Timestamps
        created_at,
        updated_at,

        -- Derived flags
        case
            when lead_status in ('qualified', 'contacted') then true
            else false
        end as is_active,

        case
            when lead_status = 'qualified' then true
            else false
        end as is_qualified,

        -- Audit columns
        current_timestamp as dbt_loaded_at

    from source
)

select * from cleaned
