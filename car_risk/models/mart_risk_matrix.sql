-- One row per in-scope brand and country: how exposed the brand is to the shift away
-- from petrol/diesel (market side) combined with how weak its parent company is (manufacturer side).
-- This measures risk CONCENTRATION in registrations, not residual-value risk.
with params as (
    select
        300  as min_regs_2025,   -- ignore tiny brands; their shares are noise
        0.5  as w_fossil,        -- weight: petrol+diesel dependence within the market score
        0.5  as w_trend,         -- weight: share loss within the market score
        0.5  as w_market,        -- weight: market score within the final risk score
        0.5  as w_maker          -- weight: manufacturer weakness within the final risk score
),
brands as (
    select b.*, s.weakness_0_100, s.status as maker_status
    from {{ ref('mart_brand_shift') }} b
    left join {{ ref('manufacturer_score') }} s on b.parent_company = s.parent_company
    where b.in_scope
),
market as (
    select
        brands.*,
        -- relative share change 2022 to 2025; a brand with no 2022 share counts as growing
        coalesce(share_2025 / nullif(share_2022, 0) - 1, 0.5) as share_trend,
        petrol_diesel_share_2025 * 100 as fossil_dependence_score,
        -- -50% or worse = 100, +50% or better = 0, linear in between
        greatest(0, least(100, (0.5 - coalesce(share_2025 / nullif(share_2022, 0) - 1, 0.5)) * 100)) as share_loss_score
    from brands
    cross join params p
    where regs_2025 >= p.min_regs_2025
),
scored as (
    select
        m.*,
        p.w_fossil * fossil_dependence_score + p.w_trend * share_loss_score as market_score,
        p.w_market * (p.w_fossil * fossil_dependence_score + p.w_trend * share_loss_score)
            + p.w_maker * weakness_0_100 as risk_score
    from market m
    cross join params p
)
select
    country, brand, parent_company,
    regs_2022, regs_2025, share_2022, share_2025, share_change_pp, share_trend,
    petrol_diesel_share_2025, bev_share_2025,
    fossil_dependence_score, share_loss_score, market_score,
    weakness_0_100 as manufacturer_weakness,
    coalesce(maker_status, 'No scorecard row') as manufacturer_status,
    risk_score,
    -- volume-weighted view: big brands with high risk come first
    regs_2025 * risk_score / 100 as risk_weighted_regs,
    rank() over (partition by country order by risk_score desc nulls last) as risk_rank,
    rank() over (partition by country order by regs_2025 * risk_score desc nulls last) as priority_rank
from scored
