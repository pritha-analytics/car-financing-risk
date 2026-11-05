select r.year, r.fuel_class, p.parent_company, sum(r.registrations) as registrations
from {{ ref('se_registrations_long') }} r
left join {{ ref('brand_parent') }} p on r.brand = p.brand
group by 1, 2, 3
