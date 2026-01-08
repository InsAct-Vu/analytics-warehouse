{{
    config(
        materialized='incremental',
        unique_key='deal_id',
        on_schema_change='fail'
    )
}}

/*
  Staging model for CRM deals

  Transformations:
  - Calculate deal age and time in current stage
  - Add flags for won/lost deals
  - Compute weighted value (value * probability)
*/

with source as (
    select * from {{ source('crm', 'raw_crm_deals') }}

    {% if is_incremental() %}
        where updated_at > (select max(updated_at) from {{ this }})
    {% endif %}
),

cleaned as (
    select
        -- Primary and foreign keys
        deal_id,
        lead_id,

        -- Deal attributes
        trim(deal_name) as deal_name,
        deal_value,
        probability,
        stage,

        -- Dates
        expected_close_date,
        actual_close_date,
        created_at,
        updated_at,

        -- Calculated metrics
        deal_value * probability as weighted_value,

        current_date - created_at::date as days_in_pipeline,

        case
            when actual_close_date is not null
            then actual_close_date::date - created_at::date
            else current_date - created_at::date
        end as deal_age_days,

        -- Status flags
        case when stage = 'closed_won' then true else false end as is_won,
        case when stage = 'closed_lost' then true else false end as is_lost,
        case when stage in ('closed_won', 'closed_lost') then true else false end as is_closed,
        case when stage not in ('closed_won', 'closed_lost') then true else false end as is_active,

        -- Audit
        current_timestamp as dbt_loaded_at

    from source
)

select * from cleaned
