"""Clean the raw OLA dataset and load it into SQLite (and export a clean CSV for Power BI).

Usage:
    python src/clean_data.py [path/to/raw.csv]

Outputs:
    data/ola_clean.csv   -> import this into Power BI
    data/ola.db          -> SQLite DB with table `ola_rides` (queries in sql/queries.sql)
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "OLA_DataSet.csv"
CLEAN_CSV = ROOT / "data" / "ola_clean.csv"
DB_PATH = ROOT / "data" / "ola.db"

NUMERIC = ["v_tat", "c_tat", "booking_value", "ride_distance", "driver_ratings", "customer_rating"]


def clean(df: pd.DataFrame) -> pd.DataFrame:
    # 1. Standardise column names -> snake_case
    df = df.copy()
    df.columns = (df.columns.str.strip().str.lower()
                  .str.replace(r"[^0-9a-z]+", "_", regex=True).str.strip("_"))

    # 2. Treat textual nulls as real missing values; trim whitespace / stray quotes
    text_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    for c in text_cols:
        df[c] = df[c].astype("string").str.strip().str.strip('"')
    df = df.replace({"null": pd.NA, "NULL": pd.NA, "": pd.NA, "nan": pd.NA, "NaN": pd.NA})

    # 3. Drop duplicates (by booking id when available)
    before = len(df)
    df = df.drop_duplicates(subset="booking_id") if "booking_id" in df else df.drop_duplicates()
    print(f"Removed {before - len(df)} duplicate rows")

    # 4. Data types
    for c in NUMERIC:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    t = pd.to_datetime(df["time"], format="%H:%M:%S", errors="coerce")
    if t.isna().any():  # fall back to flexible parsing only for rows that need it
        t = t.fillna(pd.to_datetime(df.loc[t.isna(), "time"], errors="coerce", format="mixed"))
    df["datetime"] = df["date"] + pd.to_timedelta(t.dt.hour.fillna(0), unit="h") \
        + pd.to_timedelta(t.dt.minute.fillna(0), unit="m")
    df = df.dropna(subset=["date", "booking_status"])

    # 5. Missing values: reason/category columns get explicit labels; numeric columns stay NULL
    #    (a cancelled ride has no fare/rating - imputing would distort averages)
    for c in ["canceled_rides_by_customer", "canceled_rides_by_driver",
              "incomplete_rides_reason", "payment_method"]:
        df[c] = df[c].fillna("Not Applicable")
    df["incomplete_rides"] = df["incomplete_rides"].fillna("No")
    df["incomplete_rides"] = df["incomplete_rides"].str.title()

    # 6. Derived features
    df["hour"] = df["datetime"].dt.hour
    df["day_of_week"] = df["date"].dt.day_name()
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df["is_success"] = (df["booking_status"] == "Success").astype(int)
    df["time_of_day"] = pd.cut(df["hour"], [-1, 5, 11, 16, 20, 24],
                               labels=["Night", "Morning", "Afternoon", "Evening", "Late Night"], ordered=False)
    df["time_of_day"] = df["time_of_day"].astype(str)
    df["speed_per_min"] = np.where(df["c_tat"] > 0, df["ride_distance"] / df["c_tat"], np.nan)
    return df


def main():
    if not RAW.exists():
        sys.exit(f"Raw file not found: {RAW}\nPlace the OLA dataset there, or run src/generate_sample_data.py")
    raw = pd.read_csv(RAW) if RAW.suffix.lower() == ".csv" else pd.read_excel(RAW)
    print(f"Loaded {len(raw):,} rows, {raw.shape[1]} columns")
    df = clean(raw)

    df.to_csv(CLEAN_CSV, index=False)
    out = df.copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out["datetime"] = out["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_PATH) as con:
        out.to_sql("ola_rides", con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS idx_status ON ola_rides(booking_status)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_vehicle ON ola_rides(vehicle_type)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_customer ON ola_rides(customer_id)")
    print(f"Clean rows: {len(df):,}\nSaved {CLEAN_CSV.name} and {DB_PATH.name} (table: ola_rides)")
    print(df["booking_status"].value_counts().to_string())


if __name__ == "__main__":
    main()
