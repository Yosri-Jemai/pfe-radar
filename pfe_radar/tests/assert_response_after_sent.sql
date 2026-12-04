select *
from {{ ref('fct_applications') }}
where response_date < sent_date
