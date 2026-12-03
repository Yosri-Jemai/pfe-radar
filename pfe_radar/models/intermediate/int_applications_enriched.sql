select
    a.application_id,
    a.offer_id,
    o.company,
    o.topic,
    o.domain,
    o.city,
    o.work_mode,
    o.deadline,
    a.sent_date,
    a.channel,
    a.status,
    a.response_date
from {{ ref('stg_applications') }} as a
left join {{ ref('stg_offers') }} as o
    on a.offer_id = o.offer_id
