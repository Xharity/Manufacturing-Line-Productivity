"""Build the Manufacturing Line Productivity database.

Stages the four sheets of the source workbook, loads the star schema with SQL,
creates the analysis views, runs the data quality checks and exports the model
tables to CSV for Power BI.
"""
from __future__ import annotations

import datetime as dt
import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Manufacturing_Line_Productivity.xlsx"
DB = ROOT / "data" / "manufacturing.duckdb"
SQL = ROOT / "sql"
MODEL = ROOT / "data" / "model"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("build")


def as_time(value):
    """The source stores one end time as a full date and time; keep only the time."""
    return value.time() if isinstance(value, dt.datetime) else value


def stage(con: duckdb.DuckDBPyConnection) -> None:
    book = pd.ExcelFile(RAW)
    line = book.parse("Line productivity")
    line.columns = ["date", "product", "batch", "operator", "start_time", "end_time"]
    line["start_time"] = line["start_time"].map(as_time)
    line["end_time"] = line["end_time"].map(as_time)

    products = book.parse("Products")
    products.columns = ["product", "flavor", "size", "min_batch_time"]

    factors = book.parse("Downtime factors")
    factors.columns = ["factor", "description", "operator_error"]

    # The downtime sheet is a cross tab: one row per batch, one column per factor.
    wide = book.parse("Line downtime", header=1)
    downtime = wide.melt(id_vars="Batch", var_name="factor", value_name="minutes").dropna()
    downtime = downtime.rename(columns={"Batch": "batch"})
    downtime["factor"] = downtime["factor"].astype(float).astype(int)
    downtime["batch"] = downtime["batch"].astype(int)

    for name, frame in {"stg_line": line, "stg_products": products,
                        "stg_factors": factors, "stg_downtime": downtime}.items():
        con.register("frame", frame)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM frame")
        con.unregister("frame")
        log.info("Staged %s: %s rows", name, len(frame))


def main() -> int:
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(str(DB))
    stage(con)
    for script in ["01_create_schema.sql", "02_load_from_staging.sql", "03_analysis_views.sql"]:
        log.info("Running %s", script)
        con.execute((SQL / script).read_text())

    checks = con.execute((SQL / "04_data_quality_checks.sql").read_text()).fetchall()
    failed = False
    for level, name, issues in checks:
        log.info("DQ %-8s %-58s %s", level, name, issues)
        if level == "Blocking" and issues:
            failed = True
    if failed:
        log.error("A blocking data quality check failed")
        return 1

    MODEL.mkdir(parents=True, exist_ok=True)
    tables = ["fact_batch", "fact_downtime", "dim_product", "dim_operator", "dim_factor", "dim_date"]
    for table in tables:
        con.execute(f"COPY {table} TO '{MODEL / (table + '.csv')}' (HEADER)")
    log.info("Exported %s model tables to %s", len(tables), MODEL)
    print(con.execute("SELECT * FROM v_overall").df().to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
