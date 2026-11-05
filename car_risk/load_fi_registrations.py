"""
Read the Traficom/PxWeb export (Region, Make, Driving power, Year, Months total)
into the same long format as se_registrations_long.csv, with country = FI.

Usage:  python load_fi_registrations.py <file.xlsx or .csv> [output.csv]
Requires: pip install openpyxl
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

YEARS = {2022, 2023, 2024, 2025}


def fuel_class(raw):
    s = raw.lower()
    if s == "total":
        return "total"
    if s == "petrol":
        return "petrol"
    if s == "diesel":
        return "diesel"
    if s == "electricity":
        return "bev"
    if "plug" in s:
        return "phev"
    # shortcut: Finland may not split hybrid from plug-in, so any petrol/diesel+electricity
    # label is one 'hybrid' class; split it if the label text says plug-in.
    if "electric" in s and "/" in s:
        return "hybrid"
    return "other"


def read_rows(path):
    if path.suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as fh:
            return [row for row in csv.reader(fh)]
    ws = load_workbook(path, data_only=True).active
    return [[c for c in row] for row in ws.iter_rows(values_only=True)]


def main():
    path = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("fi_registrations_long.csv")
    rows = read_rows(path)

    # header row = the row holding the year labels
    hdr = next((i for i, r in enumerate(rows)
                if sum(str(c).strip() in map(str, YEARS) for c in r if c is not None) >= 2), None)
    if hdr is None:
        sys.exit("Year header row not found")
    year_cols = {j: int(str(c).strip()) for j, c in enumerate(rows[hdr])
                 if c is not None and str(c).strip() in map(str, YEARS)}
    print("Years found:", sorted(year_cols.values()))

    # fuel is the column just left of the first year column
    fcol = min(year_cols) - 1
    mcol = fcol - 1
    make, data, problems = None, [], []
    for r in rows[hdr + 1:]:
        if len(r) <= fcol or r[fcol] is None:
            continue
        if r[mcol]:
            make = str(r[mcol]).strip()
        if make is None:
            continue
        raw = str(r[fcol]).strip()
        for j, y in year_cols.items():
            v = r[j] if j < len(r) else None
            v = 0 if v in (None, "", "-", "..") else int(float(str(v).replace(" ", "").replace(",", "")))
            data.append({"country": "FI", "year": y, "vehicle_type": "Personbil",
                         "fuel_class": fuel_class(raw), "fuel_raw": raw,
                         "brand": make, "registrations": v, "source_file": path.name})

    # Finnish names -> names used in brand_parent.csv; the market-total row is not a brand
    fix = {"Tesla Motors": "Tesla", "Campervans total": "Campervans"}
    for d in data:
        d["brand"] = fix.get(d["brand"], d["brand"])
    market = [d for d in data if d["brand"].lower().startswith("passenger")]
    data = [d for d in data if not d["brand"].lower().startswith("passenger")]

    fields = ["country", "year", "vehicle_type", "fuel_class", "fuel_raw",
              "brand", "registrations", "source_file"]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    print(f"Wrote {len(data)} rows to {out}")

    data = data + market  # checks below need the market row
    # check 1: for each brand and year, the fuel rows add up to that brand's Total row
    by = defaultdict(lambda: defaultdict(int))
    for d in data:
        by[(d["brand"], d["year"])][d["fuel_class"]] += d["registrations"]
    bad = [(k, v["total"], sum(x for c, x in v.items() if c != "total"))
           for k, v in by.items() if v["total"] != sum(x for c, x in v.items() if c != "total")]
    print(f"\nCheck 1: brand-years where fuels != Total: {len(bad)}")
    for k, t, f in bad[:15]:
        print("  ", k, "total", t, "fuels", f)

    # check 2: the brands add up to the market total row
    mk = [b for b in {d["brand"] for d in data} if b.lower().startswith("passenger")]
    print("\nCheck 2: brand sum vs market total")
    for y in sorted(YEARS):
        mt = sum(by[(m, y)]["total"] for m in mk)
        bs = sum(v["total"] for (b, yy), v in by.items() if yy == y and b not in mk)
        print(f"  {y}: market {mt:,} | brands {bs:,} | gap {mt - bs:,}")
    labels = sorted({(d["fuel_raw"], d["fuel_class"]) for d in data})
    print("\nFuel mapping used (check these):")
    for raw, c in labels:
        print(f"  {raw!r} -> {c}")


if __name__ == "__main__":
    main()
