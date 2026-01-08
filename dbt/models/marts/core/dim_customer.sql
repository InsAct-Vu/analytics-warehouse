{{
    config(
        materialized='table',
        tags=['dimension', 'core', 'scd_type_2']
    )
}}

/*
  Customer Dimension (SCD Type 2)

  Tracks customer attribute changes over time using dbt snapshots.
  Each customer may have multiple rows representing different time periods.
*/

with snapshot as (
    select * from {{ ref('snapshot_customers') }}
),

with_surrogate_key as (
    select
        -- Surrogate key (combines natural key + valid_from for uniqueness)
        {{ generate_surrogate_key(['lead_id', 'dbt_valid_from']) }} as customer_key,

        -- Natural key
        lead_id as customer_id,

        -- Customer attributes
        first_name,
        last_name,
        full_name,
        email,
        phone_normalized,
        source_channel,
        lead_status,

        -- SCD Type 2 columns
        dbt_valid_from as valid_from,
        dbt_valid_to as valid_to,
        case when dbt_valid_to is null then true else false end as is_current,

        -- Audit
        dbt_updated_at,
        current_timestamp as dbt_loaded_at

    from snapshot
)

select * from with_surrogate_key
