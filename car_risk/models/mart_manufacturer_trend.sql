-- weakness change from the first complete year to the latest complete year, per parent company
with s as (
    select * from {{ ref('manufacturer_score_year') }} where weakness_0_100 is not null
),
span as (select parent_company, min(year) as first_year, max(year) as last_year from s group by 1)
select
    sp.parent_company, sp.first_year, sp.last_year,
    a.weakness_0_100 as first_weakness,
    b.weakness_0_100 as last_weakness,
    b.weakness_0_100 - a.weakness_0_100 as weakness_change,
    case
        when sp.first_year = sp.last_year then 'not enough data'
        when b.weakness_0_100 - a.weakness_0_100 >= 5 then 'rising'
        when b.weakness_0_100 - a.weakness_0_100 <= -5 then 'falling'
        else 'flat'
    end as weakness_trend
from span sp
join s a on a.parent_company = sp.parent_company and a.year = sp.first_year
join s b on b.parent_company = sp.parent_company and b.year = sp.last_year
