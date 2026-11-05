"""
Combine Mobility Sweden exports into one long CSV for dbt.

Usage:
    python load_se_registrations.py <folder_with_xlsx_files> [output.csv]

Each export has the filters in cell A1, e.g.
  Applied filters:Slice by is AntalDrivmedelklass is BensinFordonsslag is PersonbilÅr is 2022
The script reads fuel, vehicle type and year from A1 (not from the filename).
A file with no fuel filter is tagged fuel_class = 'total'.

Requires: pip install openpyxl
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

FUEL_MAP = {
    "bensin": "petrol",
    "diesel": "diesel",
    "el": "bev",
    "elhybrid": "hybrid",
    "laddhybrid": "phev",
    "etanol": "other",
    "gas": "other",
    "ospec.": "other",
}

STOP = r"(?=Drivmedels?klass is|Fordonsslag is|År is|MånadNamn is|Slice by is|$)"


def grab(label_regex, text):
    m = re.search(label_regex + r"\s*(.*?)" + STOP, text)
    return m.group(1).strip() if m else None


def read_file(path):
    ws = load_workbook(path, data_only=True).active
    # A1 may hold line breaks or non-breaking spaces; flatten them so the labels match
    header = re.sub(r"\s+", " ", str(ws["A1"].value or "")).strip()
    fuel_raw = grab(r"Drivmedels?klass is", header)
    vehicle = grab(r"Fordonsslag is", header)
    year = grab(r"År is", header)
    month = grab(r"MånadNamn is", header)

    problems = []
    if not year or not year.isdigit():
        problems.append("year not found in A1")
    if vehicle != "Personbil":
        problems.append(f"vehicle type is {vehicle!r}, expected 'Personbil'")
    if month:
        problems.append(f"month filter present ({month}); expected full year")
    if fuel_raw is None and "Drivmedel" in header:
        # a fuel filter exists but was not parsed: never silently call it a total
        fuel_class = None
        problems.append(f"fuel filter present but not parsed; A1 = {header!r}")
    elif fuel_raw is None:
        fuel_class = "total"
    else:
        fuel_class = FUEL_MAP.get(fuel_raw.lower())
        if fuel_class is None:
            problems.append(f"fuel {fuel_raw!r} not in FUEL_MAP (several fuels ticked?)")

    # find the table: header row has 'Fabrikat' in column A
    start = None
    for r in range(1, 15):
        if str(ws.cell(r, 1).value or "").strip() == "Fabrikat":
            start = r + 1
            break
    if start is None:
        problems.append("'Fabrikat' header row not found")
        return [], problems

    rows = []
    for r in range(start, ws.max_row + 1):
        brand = ws.cell(r, 1).value
        qty = ws.cell(r, 2).value
        if brand is None or qty is None:
            continue
        rows.append({
            "country": "SE",
            "year": int(year) if year and year.isdigit() else None,
            "vehicle_type": vehicle,
            "fuel_class": fuel_class,
            "fuel_raw": fuel_raw or "",
            "brand": str(brand).strip(),
            "registrations": int(qty),
            "source_file": path.name,
        })
    return rows, problems


def main():
    folder = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("se_registrations_long.csv")
    files = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))
    if not files:
        sys.exit(f"No .xlsx files in {folder}")

    all_rows, seen = [], {}
    for f in files:
        rows, problems = read_file(f)
        for p in problems:
            print(f"WARNING {f.name}: {p}")
        if rows:
            key = (rows[0]["year"], rows[0]["fuel_class"], rows[0]["fuel_raw"])
            if key in seen:
                print(f"WARNING {f.name}: same year/fuel as {seen[key]} (duplicate export?)")
            seen[key] = f.name
        all_rows.extend(rows)

    fields = ["country", "year", "vehicle_type", "fuel_class", "fuel_raw",
              "brand", "registrations", "source_file"]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)
    print(f"\nWrote {len(all_rows)} rows from {len(files)} files to {out}")

    # check: the fuel files should add up to slightly below the total
    totals = defaultdict(lambda: defaultdict(int))
    for r in all_rows:
        totals[r["year"]][r["fuel_class"]] += r["registrations"]
    print("\nCheck per year (sum of fuel files vs total file):")
    for year in sorted(k for k in totals if k is not None):
        t = totals[year]
        fuels = sum(v for k, v in t.items() if k != "total")
        total = t.get("total")
        if total:
            gap = total - fuels
            print(f"  {year}: fuels {fuels:,} | total {total:,} | gap {gap:,} ({gap / total:.1%})")
        else:
            print(f"  {year}: fuels {fuels:,} | no total file found")
    print("A small positive gap is normal (ethanol, gas, unspecified). "
          "A large or negative gap means a file is missing or wrong.")


if __name__ == "__main__":
    main()