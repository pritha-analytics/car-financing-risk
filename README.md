# Car financing risk: which brands to look at first

Individual Project, Hyper Island Data Analyst 27. A Power BI screening tool that combines new-car registrations (Sweden and Finland, 2022 to 2025) with a financial-strength score for the manufacturers behind each brand, so a credit analyst can see which brands to look at first as the market moves to electric.

It measures **risk concentration in new-car registrations**. It is a screening tool, not residual-value risk and not a loss forecast. It uses public data only.

## What is in the project

| Path | What it is |
|---|---|
| `visualization.pbix` | Power BI report (country filter, heat map, ranking, manufacturer trend, limits box) |
| `car_risk/seeds/` | Registrations (`se_`, `fi_registrations_long.csv`), `brand_parent.csv`, `manufacturer_score*.csv` |
| `car_risk/models/` | dbt models |
| `sweden source/` | Mobility Sweden exports and `load_se_registration.py` |
| `finland source/` | Traficom export |
| `car_risk/load_fi_registrations.py` | Finland loader |
| `car_risk/export_for_powerbi.py` | Writes `powerbi_export/` for Power BI |
| `manufacturer_scorecard_trend.xlsx` | Company figures and sources, 2022 to 2025 |

## How to run it

Create `~/.dbt/profiles.yml` with a DuckDB profile (name must match `profile:` in `car_risk/dbt_project.yml`), pointing at `car_risk.duckdb`.

    cd car_risk
    python -m dbt.cli.main seed
    python -m dbt.cli.main run
    python export_for_powerbi.py

Reload Sweden: `python "sweden source\load_se_registration.py" "sweden source" seeds\se_registrations_long.csv`
Reload Finland: `python load_fi_registrations.py "..\finland source\ensirek_20261102-163806.xlsx" seeds\fi_registrations_long.csv`

The Power BI file reads `powerbi_export` from a local path, so repoint the data source after downloading.

Then open `visualization.pbix` and refresh. To reload a country: `python load_se_registration.py sweden_source se_registrations_long.csv`, or `python load_fi_registrations.py finland_source\<file>.xlsx car_risk\seeds\fi_registrations_long.csv`. Both loaders print reconciliation checks (fuel rows against totals).

## How the score works

- **Manufacturer weakness (0 to 100):** net debt/EBITDA 40%, operating margin 35%, electric share of sales 25%, each scored 1 to 5 (net cash scores 5).
- **Market score:** half petrol/diesel dependence in 2025, half market share lost since 2022.
- **Risk score:** half market score, half manufacturer weakness. Priority is risk multiplied by 2025 registrations. Brands under 300 cars are left out.
- **Sensitivity:** five weight scenarios in `mart_risk_sensitivity`.

## Data sources

- Mobility Sweden: new passenger-car registrations by brand and fuel type (36 Excel exports).
- Traficom (Finland): first registrations of passenger cars by make and driving power. https://tieto.traficom.fi/en/statistics/statistics-road-vehicles-registered-first-time
- Annual and integrated reports 2022 to 2025: Volkswagen Group, Volvo Cars, Stellantis, Toyota Motor, Hyundai Motor, BMW Group, Mercedes-Benz Group, Tesla.
- Norway was checked and not used: Statistics Norway table 14020 has fuel by month but no brand. https://www.ssb.no/en/statbank1/table/14020/

## Known limits

- Hyundai Motor Group is not scored (no comparable debt figure), so Kia and Hyundai are not ranked.
- Volvo Cars is scored for 2025 only, on a provisional electric share.
- Finland counts ordinary hybrids as petrol, so petrol/diesel dependence is overstated for hybrid-heavy brands (for example Toyota, Lexus).
- Margins are on mixed bases (adjusted and reported); weights and thresholds are judgment calls tested in five scenarios.
