with r as (
    select country, year, fuel_class, brand, registrations from {{ ref('se_registrations_long') }}
    union all
    select country, year, fuel_class, brand, registrations from {{ ref('fi_registrations_long') }}
)
select
    r.country,
    r.year,
    r.fuel_class,
    case when upper(r.brand) in ('SEAT', 'CUPRA') then 'SEAT/CUPRA' else r.brand end as brand,
    coalesce(p.parent_company, 'UNMAPPED') as parent_company,
    coalesce(p.in_scope, false) as in_scope,
    r.registrations
from r
-- lower() because Finland writes Skoda/Cupra/Mini/Smart where Sweden has different casing
left join {{ ref('brand_parent') }} p on lower(r.brand) = lower(p.brand)
where r.year between 2022 and 2025
