{{ config(materialized='incremental', unique_key='application_id', on_schema_change='fail') }}

select
    application_id,
    offer_id,
    company,
    domain,
    channel,
    status,
    sent_date,
    response_date,
    (response_date - sent_date) as days_to_response,
    (response_date is null) as is_open
from {{ ref('int_applications_enriched') }}

{% if is_incremental() %}
    where sent_date >= (
        select coalesce(max(sent_date), date '1900-01-01') - 3
        from {{ this }}
    )
{% endif %}
