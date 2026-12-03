select
    application_id,
    offer_id,
    cast(sent_date as date) as sent_date,
    lower(trim(channel)) as channel,
    lower(trim(status)) as status,
    cast(response_date as date) as response_date
from {{ source('raw', 'raw_applications') }}
