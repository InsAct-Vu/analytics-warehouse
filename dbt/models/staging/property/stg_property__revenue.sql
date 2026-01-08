{{
    config(
        materialized='incremental',
        unique_key='revenue_id',
        on_schema_change='fail'
    )
}}

with source as (
    select * from {{ source('property', 'raw_property_revenue') }}

    {% if is_incremental() %}
        where transaction_date > (select max(transaction_date) from {{ this }})
    {% endif %}
),

cleaned as (
    select
        revenue_id,
        unit_id,
        transaction_date,
        revenue_type,
        amount,
        payment_method,
        invoice_id,

        -- Audit
        current_timestamp as dbt_loaded_at

    from source
    where amount >= 0  -- Data quality: revenue should be non-negative
)

select * from cleaned
