"""Recalculate every figure used in the Manufacturing Line Productivity report straight from the raw workbook
with pandas, and compare it with the SQL views in the DuckDB database. Exits 1 on any mismatch."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
book = pd.ExcelFile(ROOT / "data" / "raw" / "Manufacturing_Line_Productivity.xlsx")
con = duckdb.connect(str(ROOT / "data" / "manufacturing.duckdb"), read_only=True)
q = lambda sql: con.execute(sql).fetchall()  # noqa: E731

as_time = lambda v: v.time() if isinstance(v, dt.datetime) else v  # noqa: E731
line = book.parse("Line productivity")
products = book.parse("Products")
factors = book.parse("Downtime factors")
wide = book.parse("Line downtime", header=1)
down = wide.melt(id_vars="Batch", var_name="Factor", value_name="Minutes").dropna()
down["Factor"] = down["Factor"].astype(float).astype(int)
down = down.merge(factors, on="Factor")


def minutes(row):
    s = dt.datetime.combine(dt.date(2000, 1, 1), as_time(row["Start Time"]))
    e = dt.datetime.combine(dt.date(2000, 1, 1), as_time(row["End Time"]))
    if e < s:
        e += dt.timedelta(days=1)
    return (e - s).seconds / 60


line["dur"] = line.apply(minutes, axis=1)
line = line.merge(products, on="Product")
line["dt"] = line["Batch"].map(down.groupby("Batch")["Minutes"].sum()).fillna(0)
op_err = down[down["Operator Error"] == "Yes"]


def eff(frame):
    return frame["Min batch time"].sum() / frame["dur"].sum()


ops = {o: g for o, g in line.groupby("Operator")}
checks = [
    ("Batches", 38, len(line), q("SELECT batches FROM v_overall")[0][0]),
    ("Total minutes", 3858, line["dur"].sum(), q("SELECT total_minutes FROM v_overall")[0][0]),
    ("Minimum minutes", 2470, line["Min batch time"].sum(), q("SELECT minimum_minutes FROM v_overall")[0][0]),
    ("Downtime minutes", 1388, down["Minutes"].sum(), q("SELECT downtime_minutes FROM v_overall")[0][0]),
    ("Line efficiency %", 64, round(eff(line) * 100), round(q("SELECT line_efficiency FROM v_overall")[0][0] * 100)),
    ("Operator error minutes", 776, op_err["Minutes"].sum(), q("SELECT minutes FROM v_cause_group WHERE cause_group='Operator error'")[0][0]),
    ("Operator error share %", 56, round(op_err["Minutes"].sum() / down["Minutes"].sum() * 100),
     round(q("SELECT share FROM v_cause_group WHERE cause_group='Operator error'")[0][0] * 100)),
    ("Equipment and supply minutes", 612, down["Minutes"].sum() - op_err["Minutes"].sum(),
     q("SELECT minutes FROM v_cause_group WHERE cause_group='Equipment and supply'")[0][0]),
    ("Causes with downtime", 11, down["Factor"].nunique(), q("SELECT COUNT(*) FROM v_factor_downtime")[0][0]),
    ("Machine adjustment minutes", 332, down.loc[down.Description == "Machine adjustment", "Minutes"].sum(),
     q("SELECT minutes FROM v_factor_downtime WHERE factor='Machine adjustment'")[0][0]),
    ("Machine adjustment share %", 24, round(332 / down["Minutes"].sum() * 100),
     round(q("SELECT share_of_downtime FROM v_factor_downtime WHERE factor='Machine adjustment'")[0][0] * 100)),
    ("Machine failure minutes", 254, down.loc[down.Description == "Machine failure", "Minutes"].sum(),
     q("SELECT minutes FROM v_factor_downtime WHERE factor='Machine failure'")[0][0]),
    ("Inventory shortage minutes", 225, down.loc[down.Description == "Inventory shortage", "Minutes"].sum(),
     q("SELECT minutes FROM v_factor_downtime WHERE factor='Inventory shortage'")[0][0]),
    ("Batch change minutes", 160, down.loc[down.Description == "Batch change", "Minutes"].sum(),
     q("SELECT minutes FROM v_factor_downtime WHERE factor='Batch change'")[0][0]),
    ("Batch coding error minutes", 145, down.loc[down.Description == "Batch coding error", "Minutes"].sum(),
     q("SELECT minutes FROM v_factor_downtime WHERE factor='Batch coding error'")[0][0]),
    ("Top five causes share %", 80, round(down.groupby("Description")["Minutes"].sum().nlargest(5).sum() / down["Minutes"].sum() * 100),
     round(q("SELECT cumulative_share FROM v_factor_downtime WHERE rank = 5")[0][0] * 100)),
    ("Charlie efficiency %", 67, round(eff(ops["Charlie"]) * 100), round(q("SELECT efficiency FROM v_operator WHERE operator='Charlie'")[0][0] * 100)),
    ("Mac efficiency %", 61, round(eff(ops["Mac"]) * 100), round(q("SELECT efficiency FROM v_operator WHERE operator='Mac'")[0][0] * 100)),
    ("Charlie batches", 11, len(ops["Charlie"]), q("SELECT batches FROM v_operator WHERE operator='Charlie'")[0][0]),
    ("Mac batches", 8, len(ops["Mac"]), q("SELECT batches FROM v_operator WHERE operator='Mac'")[0][0]),
    ("Mac downtime per batch", 42, round(ops["Mac"]["dt"].mean()), round(q("SELECT downtime_per_batch FROM v_operator WHERE operator='Mac'")[0][0])),
    ("Dennis downtime per batch", 38, round(ops["Dennis"]["dt"].mean()), round(q("SELECT downtime_per_batch FROM v_operator WHERE operator='Dennis'")[0][0])),
    ("Dee downtime per batch", 34, round(ops["Dee"]["dt"].mean()), round(q("SELECT downtime_per_batch FROM v_operator WHERE operator='Dee'")[0][0])),
    ("Charlie downtime per batch", 35, round(ops["Charlie"]["dt"].mean()), round(q("SELECT downtime_per_batch FROM v_operator WHERE operator='Charlie'")[0][0])),
]
pivot = op_err.merge(line[["Batch", "Operator"]], on="Batch").pivot_table(index="Description", columns="Operator", values="Minutes", aggfunc="sum")
mx = lambda o, f: q(f"SELECT minutes FROM v_operator_error_matrix WHERE operator='{o}' AND factor='{f}'")[0][0]  # noqa: E731
checks += [
    ("Mac batch change minutes", 130, pivot.loc["Batch change", "Mac"], mx("Mac", "Batch change")),
    ("Dennis machine adjustment minutes", 120, pivot.loc["Machine adjustment", "Dennis"], mx("Dennis", "Machine adjustment")),
    ("Charlie machine adjustment minutes", 118, pivot.loc["Machine adjustment", "Charlie"], mx("Charlie", "Machine adjustment")),
    ("Dee machine adjustment minutes", 79, pivot.loc["Machine adjustment", "Dee"], mx("Dee", "Machine adjustment")),
    ("Operators with batch coding errors", 4, pivot.loc["Batch coding error"].notna().sum(),
     q("SELECT COUNT(*) FROM v_operator_error_matrix WHERE factor='Batch coding error'")[0][0]),
]
prod = {p: g for p, g in line.groupby("Product")}
day = line.groupby(line["Date"].dt.date)
checks += [
    ("Lemon lime efficiency %", 68, round(eff(prod["LE-600"]) * 100), round(q("SELECT efficiency FROM v_product WHERE product_code='LE-600'")[0][0] * 100)),
    ("Diet cola efficiency %", 68, round(eff(prod["DC-600"]) * 100), round(q("SELECT efficiency FROM v_product WHERE product_code='DC-600'")[0][0] * 100)),
    ("Orange efficiency %", 44, round(eff(prod["OR-600"]) * 100), round(q("SELECT efficiency FROM v_product WHERE product_code='OR-600'")[0][0] * 100)),
    ("Orange batches", 1, len(prod["OR-600"]), q("SELECT batches FROM v_product WHERE product_code='OR-600'")[0][0]),
    ("Cola 600 ml batches", 15, len(prod["CO-600"]), q("SELECT batches FROM v_product WHERE product_code='CO-600'")[0][0]),
    ("Lowest daily efficiency %", 62, round(min(eff(g) for _, g in day) * 100), round(q("SELECT MIN(efficiency) FROM v_day")[0][0] * 100)),
    ("Highest daily efficiency %", 75, round(max(eff(g) for _, g in day) * 100), round(q("SELECT MAX(efficiency) FROM v_day")[0][0] * 100)),
    ("2 September downtime", 503, day.get_group(dt.date(2024, 9, 2))["dt"].sum(), q("SELECT downtime_minutes FROM v_day WHERE date_key='2024-09-02'")[0][0]),
    ("2 September batches", 11, len(day.get_group(dt.date(2024, 9, 2))), q("SELECT batches FROM v_day WHERE date_key='2024-09-02'")[0][0]),
    ("3 September batches", 1, len(day.get_group(dt.date(2024, 9, 3))), q("SELECT batches FROM v_day WHERE date_key='2024-09-03'")[0][0]),
]

bad = 0
for name, reported, pandas_value, sql_value in checks:
    ok = float(reported) == float(pandas_value) == float(sql_value)
    bad += not ok
    print(f"{'OK ' if ok else 'BAD'} {name:38} report {reported:>6}  pandas {pandas_value:>8}  sql {sql_value:>8}")
print(f"\n{len(checks)} figures checked, {bad} mismatches")
sys.exit(1 if bad else 0)
