with y as (
    select
        country,
        year,
        sum(case when fuel_class = 'total' then registrations end) as total_regs,
        sum(case when fuel_class in ('petrol', 'diesel') then registrations end) as petrol_diesel_regs,
        sum(case when fuel_class = 'hybrid' then registrations end) as hybrid_regs,
        sum(case when fuel_class = 'phev' then registrations end) as phev_regs,
        sum(case when fuel_class = 'bev' then registrations end) as bev_regs
    from {{ ref('stg_reg_se') }}
    group by country, year
),
s as (
    select
        country,
        year,
        total_regs,
        petrol_diesel_regs * 1.0 / total_regs as petrol_diesel_share,
        hybrid_regs * 1.0 / total_regs as hybrid_share,
        phev_regs * 1.0 / total_regs as phev_share,
        bev_regs * 1.0 / total_regs as bev_share
    from y
)
select
    *,
    (petrol_diesel_share - first_value(petrol_diesel_share) over (partition by country order by year)) * 100
        as petrol_diesel_change_pp_vs_2022
from s
