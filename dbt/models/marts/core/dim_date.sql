{{
    config(
        materialized='table',
        tags=['dimension', 'core']
    )
}}

/*
  Date Dimension (SCD Type 0)

  Generates a calendar table for the date range specified in project variables.
  This is a conformed dimension used by all fact tables.
*/

with date_spine as (
    {{
        dbt_utils.date_spine(
            datepart="day",
            start_date="cast('" ~ var('start_date', '2020-01-01') ~ "' as date)",
            end_date="cast('" ~ var('end_date', '2030-12-31') ~ "' as date)"
        )
    }}
),

date_dimension as (
    select
        -- Surrogate key in YYYYMMDD format
        to_char(date_day, 'YYYYMMDD')::integer as date_key,

        -- Actual date
        date_day as date_actual,

        -- Day attributes
        extract(day from date_day)::integer as day_of_month,
        extract(doy from date_day)::integer as day_of_year,
        extract(dow from date_day)::integer as day_of_week,
        to_char(date_day, 'Day') as day_name,
        to_char(date_day, 'Dy') as day_name_short,

        -- Week attributes
        extract(week from date_day)::integer as week_of_year,
        date_trunc('week', date_day)::date as week_start_date,

        -- Month attributes
        extract(month from date_day)::integer as month_number,
        to_char(date_day, 'Month') as month_name,
        to_char(date_day, 'Mon') as month_name_short,
        date_trunc('month', date_day)::date as month_start_date,

        -- Quarter attributes
        extract(quarter from date_day)::integer as quarter,
        'Q' || extract(quarter from date_day)::text as quarter_name,
        date_trunc('quarter', date_day)::date as quarter_start_date,

        -- Year attributes
        extract(year from date_day)::integer as year,

        -- Fiscal year (assuming fiscal year = calendar year for this business)
        extract(year from date_day)::integer as fiscal_year,
        extract(quarter from date_day)::integer as fiscal_quarter,
        extract(month from date_day)::integer as fiscal_month,

        -- Flags
        case when extract(dow from date_day) in (0, 6) then true else false end as is_weekend,
        false as is_holiday,  -- Would be populated from seed data in production

        -- Relative date flags
        case when date_day = current_date then true else false end as is_today,
        case when date_day = current_date - interval '1 day' then true else false end as is_yesterday,
        case when date_day >= date_trunc('month', current_date) then true else false end as is_current_month,
        case when date_day >= date_trunc('year', current_date) then true else false end as is_current_year

    from date_spine
)

select * from date_dimension
