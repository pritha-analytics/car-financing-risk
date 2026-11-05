-- Does the top 5 change if the weights change? One row per weight scenario.
-- w_market + w_maker = 1 and w_fossil + w_trend = 1 in every scenario.
with scenarios as (
    select * from (values
        (1, 'base 50/50',               0.5, 0.5, 0.5, 0.5),
        (2, 'market-heavy 70/30',       0.5, 0.5, 0.7, 0.3),
        (3, 'maker-heavy 30/70',        0.5, 0.5, 0.3, 0.7),
        (4, 'market = fossil only',     1.0, 0.0, 0.5, 0.5),
        (5, 'market = share loss only', 0.0, 1.0, 0.5, 0.5)
    ) as t(scenario_no, scenario, w_fossil, w_trend, w_market, w_maker)
),
scored as (
    select
        m.country, s.scenario_no, s.scenario, m.brand, m.regs_2025,
        s.w_market * (s.w_fossil * m.fossil_dependence_score + s.w_trend * m.share_loss_score)
            + s.w_maker * m.manufacturer_weakness as risk_score
    from {{ ref('mart_risk_matrix') }} m
    cross join scenarios s
    where m.manufacturer_weakness is not null   -- unscored parents (Hyundai) are left out
),
ranked as (
    select *,
        row_number() over (partition by country, scenario_no order by risk_score * regs_2025 desc) as priority_rank,
        row_number() over (partition by country, scenario_no order by risk_score desc) as risk_rank
    from scored
)
select
    country, scenario_no, scenario,
    string_agg(case when priority_rank <= 5 then brand end, ', ' order by priority_rank) as top5_priority,
    string_agg(case when risk_rank <= 5 then brand end, ', ' order by risk_rank) as top5_risk_per_car
from ranked
group by country, scenario_no, scenario
order by country, scenario_no
