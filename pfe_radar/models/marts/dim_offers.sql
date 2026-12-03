select
    offer_id,
    company,
    topic,
    domain,
    city,
    work_mode,
    tech_stack,
    deadline,
    (deadline - current_date) as days_until_deadline,
    (deadline < current_date) as deadline_passed
from {{ ref('stg_offers') }}
