with offers as (
    select
        domain,
        count(*)::integer as offers_count
    from {{ ref('dim_offers') }}
    group by domain
),

applications as (
    select
        domain,
        count(*)::integer as applications_count,
        count(*) filter (where status = 'interview')::integer as interviews_count,
        count(*) filter (where is_open)::integer as open_applications
    from {{ ref('fct_applications') }}
    group by domain
)

select
    offers.domain,
    offers.offers_count,
    coalesce(applications.applications_count, 0) as applications_count,
    coalesce(applications.interviews_count, 0) as interviews_count,
    coalesce(applications.open_applications, 0) as open_applications
from offers
left join applications on offers.domain = applications.domain
