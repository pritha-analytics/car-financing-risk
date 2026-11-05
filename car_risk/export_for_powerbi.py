"""Export the dbt results to CSV files for Power BI.
Run from the car_risk folder:  python export_for_powerbi.py
Writes three files to ..\\powerbi_export\\ """
from pathlib import Path
import duckdb

out = Path("..") / "powerbi_export"
out.mkdir(exist_ok=True)
con = duckdb.connect("car_risk.duckdb", read_only=True)

def save(sql, name):
    path = (out / name).resolve()
    con.execute(f"copy ({sql}) to '{path.as_posix()}' (header, delimiter ',')")
    print("wrote", path)

# 1. one row per brand: for tables, bars and cards
save("select * from main.mart_risk_matrix order by priority_rank", "risk_matrix.csv")

# 2. long format (brand x metric): for the heat map matrix visual
metrics = [
    (1, "Petrol/diesel dependence", "fossil_dependence_score"),
    (2, "Share loss since 2022", "share_loss_score"),
    (3, "Market score", "market_score"),
    (4, "Manufacturer weakness", "manufacturer_weakness"),
    (5, "Risk score", "risk_score"),
]
union = " union all ".join(
    f"select country, brand, parent_company, regs_2025, priority_rank, "
    f"{no} as metric_order, '{label}' as metric, {col} as score from main.mart_risk_matrix"
    for no, label, col in metrics)
save(union, "risk_heatmap_long.csv")

# 3. the weight-sensitivity table
save("select * from main.mart_risk_sensitivity order by scenario_no", "risk_sensitivity.csv")

# 4. manufacturer weakness by year and its trend
save("select * from main.manufacturer_score_year order by parent_company, year", "manufacturer_by_year.csv")
save("select * from main.mart_manufacturer_trend order by parent_company", "manufacturer_trend.csv")
