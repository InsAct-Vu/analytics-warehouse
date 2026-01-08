{{
    config(
        materialized='incremental',
        unique_key='revenue_id',
        on_schema_change='fail',
        tags=['fact', 'finance']
    )
}}

/*
  Revenue Fact Table

  Grain: One row per revenue transaction
  Type: Transaction fact table
  Measures: revenue_amount (additive)
*/

with revenue as (
    select * from {{ ref('stg_property__revenue') }}

    {% if is_incremental() %}
        where transaction_date > (
            select max(d.date_actual)
            from {{ this }} f
            join {{ ref('dim_date') }} d on f.date_key = d.date_key
        )
    {% endif %}
),

-- Join to dim_date for date key
with_date_key as (
    select
        r.*,
        d.date_key
    from revenue r
    left join {{ ref('dim_date') }} d
        on r.transaction_date = d.date_actual
),

-- Join to dim_property for property key (current record only)
with_property_key as (
    select
        r.*,
        p.property_key
    from with_date_key r
    left join {{ ref('stg_property__units') }} p
        on r.unit_id = p.unit_id
),

final as (
    select
        -- Surrogate fact key
        {{ generate_surrogate_key(['revenue_id']) }} as revenue_key,

        -- Foreign keys to dimensions
        date_key,
        property_key,

        -- Degenerate dimensions (transaction details)
        revenue_id,
        unit_id,
        revenue_type,
        payment_method,
        invoice_id,

        -- Measures (additive facts)
        amount as revenue_amount,

        -- Audit columns
        transaction_date,
        current_timestamp as dbt_updated_at,
        'property_system' as source_system

    from with_property_key
    where date_key is not null  -- Data quality: ensure valid date
)

select * from final
