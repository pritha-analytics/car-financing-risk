-- one row per brand: 2022 vs 2025 market share and petrol/diesel dependence
with by_year as (
    select
        country, year, brand, parent_company, in_scope,
        coalesce(sum(case when fuel_class = 'total' then registrations end), 0) as total_regs,
        coalesce(sum(case when fuel_class in ('petrol', 'diesel') then registrations end), 0) as petrol_diesel_regs,
        coalesce(sum(case when fuel_class = 'bev' then registrations end), 0) as bev_regs
    from {{ ref('stg_reg_se') }}
    group by country, year, brand, parent_company, in_scope
),
shares as (
    select
        *,
        total_regs * 1.0 / sum(total_regs) over (partition by country, year) as market_share,
        petrol_diesel_regs * 1.0 / nullif(total_regs, 0) as petrol_diesel_share_of_brand,
        bev_regs * 1.0 / nullif(total_regs, 0) as bev_share_of_brand
    from by_year
)
select
    coalesce(a.country, b.country) as country,
    coalesce(a.brand, b.brand) as brand,
    coalesce(a.parent_company, b.parent_company) as parent_company,
    coalesce(a.in_scope, b.in_scope) as in_scope,
    coalesce(a.total_regs, 0) as regs_2022,
    coalesce(b.total_regs, 0) as regs_2025,
    coalesce(a.market_share, 0) as share_2022,
    coalesce(b.market_share, 0) as share_2025,
    (coalesce(b.market_share, 0) - coalesce(a.market_share, 0)) * 100 as share_change_pp,
    a.petrol_diesel_share_of_brand as petrol_diesel_share_2022,
    b.petrol_diesel_share_of_brand as petrol_diesel_share_2025,
    b.bev_share_of_brand as bev_share_2025
from (select * from shares where year = 2022) a
full outer join (select * from shares where year = 2025) b
    on a.country = b.country and a.brand = b.brand
