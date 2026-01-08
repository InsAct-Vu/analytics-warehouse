{{
    config(
        materialized='table'
    )
}}

/*
  Staging model for property units

  Note: Master data uses full table refresh
  Transformations:
  - Standardize location fields
  - Add derived unit category
*/

with source as (
    select * from {{ source('property', 'raw_property_units') }}
),

cleaned as (
    select
        -- Primary key
        unit_id,

        -- Property information
        trim(property_name) as property_name,
        unit_number,
        unit_type,
        square_feet,

        -- Location (standardized)
        trim(upper(city)) as city,
        upper(state) as state,
        zip_code,

        -- Derived unit category
        case
            when square_feet < 600 then 'Small'
            when square_feet < 1000 then 'Medium'
            when square_feet < 1500 then 'Large'
            else 'Extra Large'
        end as unit_size_category,

        -- Status
        acquisition_date,
        is_active,

        -- Audit
        current_timestamp as dbt_loaded_at

    from source
)

select * from cleaned
