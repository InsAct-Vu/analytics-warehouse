{% snapshot snapshot_customers %}

{{
    config(
        target_schema='snapshots',
        unique_key='lead_id',
        strategy='timestamp',
        updated_at='updated_at',
        invalidate_hard_deletes=True
    )
}}

/*
  SCD Type 2 snapshot for customer dimension

  Tracks historical changes to customer attributes over time.
  Creates new records when customer data changes, preserving full history.
*/

select
    lead_id,
    first_name,
    last_name,
    full_name,
    email,
    phone_normalized,
    source_channel,
    lead_status,
    updated_at

from {{ ref('stg_crm__leads') }}

{% endsnapshot %}
