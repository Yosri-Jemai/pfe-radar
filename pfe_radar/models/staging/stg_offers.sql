select
    offer_id,
    trim(company) as company,
    trim(topic) as topic,
    trim(domain) as domain,
    trim(city) as city,
    lower(trim(work_mode)) as work_mode,
    string_to_array(lower(tech_stack), ';') as tech_stack,
    cast(deadline as date) as deadline
from {{ source('raw', 'raw_offers') }}
