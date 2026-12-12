"""Ola Ride Insights - Streamlit app.

Run:  streamlit run app.py
"""
import os
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).parent
DB_PATH = ROOT / "data" / "ola.db"
SQL_FILE = ROOT / "sql" / "queries.sql"

st.set_page_config(page_title="Ola Ride Insights", page_icon="🚖", layout="wide")


# ---------- data access ----------
@st.cache_data(show_spinner=False)
def run_query(sql: str) -> pd.DataFrame:
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        return pd.read_sql_query(sql, con)


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    df = run_query("SELECT * FROM ola_rides")
    df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(show_spinner=False)
def parse_named_queries() -> list[tuple[str, str]]:
    """Split sql/queries.sql into (title, sql) pairs using the '-- N. title' comments."""
    out, title, buf = [], None, []
    for line in SQL_FILE.read_text().splitlines():
        if line[:3] == "-- " and line[3:4].isdigit():
            if title:
                out.append((title, "\n".join(buf).strip()))
            title, buf = line[3:].strip(), []
        elif title and not line.startswith("--"):
            buf.append(line)
    if title:
        out.append((title, "\n".join(buf).strip()))
    return out


if not DB_PATH.exists():
    st.error("Database not found. Run `python src/clean_data.py` first.")
    st.stop()

df_all = load_data()

# ---------- sidebar filters ----------
st.sidebar.title("🚖 Filters")
dmin, dmax = df_all["date"].min().date(), df_all["date"].max().date()
date_range = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
vehicles = st.sidebar.multiselect("Vehicle type", sorted(df_all["vehicle_type"].dropna().unique()))
statuses = st.sidebar.multiselect("Booking status", sorted(df_all["booking_status"].unique()))

df = df_all
if isinstance(date_range, tuple) and len(date_range) == 2:
    df = df[(df["date"].dt.date >= date_range[0]) & (df["date"].dt.date <= date_range[1])]
if vehicles:
    df = df[df["vehicle_type"].isin(vehicles)]
if statuses:
    df = df[df["booking_status"].isin(statuses)]

st.title("Ola Ride Insights")
if df.empty:
    st.warning("No rides match the current filters.")
    st.stop()

success = df[df["booking_status"] == "Success"]

# ---------- KPIs ----------
k = st.columns(5)
k[0].metric("Total bookings", f"{len(df):,}")
k[1].metric("Success rate", f"{len(success) / len(df):.1%}")
k[2].metric("Revenue (successful)", f"₹{success['booking_value'].sum():,.0f}")
k[3].metric("Avg ride distance", f"{success['ride_distance'].mean():.1f} km" if len(success) else "–")
k[4].metric("Avg driver rating", f"{success['driver_ratings'].mean():.2f}" if len(success) else "–")

tabs = st.tabs(["Overall", "Vehicle Type", "Revenue", "Cancellation", "Ratings", "SQL Explorer", "Power BI"])

# ---------- Overall ----------
with tabs[0]:
    c1, c2 = st.columns(2)
    daily = df.groupby("date").size().reset_index(name="rides")
    c1.plotly_chart(px.line(daily, x="date", y="rides", title="Ride volume over time"), width="stretch")
    status_ct = df["booking_status"].value_counts().reset_index()
    status_ct.columns = ["booking_status", "rides"]
    c2.plotly_chart(px.pie(status_ct, names="booking_status", values="rides", hole=0.45,
                           title="Booking status breakdown"), width="stretch")
    hourly = df.groupby("hour").size().reset_index(name="rides")
    st.plotly_chart(px.bar(hourly, x="hour", y="rides", title="Demand by hour of day (peak-hour analysis)"),
                    width="stretch")

# ---------- Vehicle type ----------
with tabs[1]:
    dist = success.groupby("vehicle_type")["ride_distance"].sum().nlargest(5).reset_index()
    st.plotly_chart(px.bar(dist, x="vehicle_type", y="ride_distance",
                           title="Top 5 vehicle types by total ride distance (km)"), width="stretch")
    avg = success.groupby("vehicle_type")["ride_distance"].mean().round(2).reset_index()
    st.dataframe(avg.rename(columns={"ride_distance": "avg_ride_distance"}), width="stretch", hide_index=True)

# ---------- Revenue ----------
with tabs[2]:
    c1, c2 = st.columns(2)
    pay = success.groupby("payment_method")["booking_value"].sum().reset_index()
    c1.plotly_chart(px.pie(pay, names="payment_method", values="booking_value", hole=0.45,
                           title="Revenue by payment method"), width="stretch")
    top = success.groupby("customer_id")["booking_value"].sum().nlargest(5).reset_index()
    c2.plotly_chart(px.bar(top, x="customer_id", y="booking_value",
                           title="Top 5 customers by total booking value"), width="stretch")
    day_dist = success.groupby("date")["ride_distance"].sum().reset_index()
    st.plotly_chart(px.line(day_dist, x="date", y="ride_distance", title="Ride distance per day (km)"),
                    width="stretch")

# ---------- Cancellation ----------
with tabs[3]:
    c1, c2 = st.columns(2)
    cust = df[df["booking_status"] == "Canceled by Customer"]["canceled_rides_by_customer"].value_counts().reset_index()
    cust.columns = ["reason", "rides"]
    drv = df[df["booking_status"] == "Canceled by Driver"]["canceled_rides_by_driver"].value_counts().reset_index()
    drv.columns = ["reason", "rides"]
    c1.plotly_chart(px.bar(cust, x="rides", y="reason", orientation="h",
                           title="Cancellation reasons - customers"), width="stretch")
    c2.plotly_chart(px.bar(drv, x="rides", y="reason", orientation="h",
                           title="Cancellation reasons - drivers"), width="stretch")

# ---------- Ratings ----------
with tabs[4]:
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.histogram(success, x="driver_ratings", nbins=10, title="Driver ratings distribution"),
                    width="stretch")
    c2.plotly_chart(px.histogram(success, x="customer_rating", nbins=10, title="Customer ratings distribution"),
                    width="stretch")
    by_v = success.groupby("vehicle_type")[["customer_rating", "driver_ratings"]].mean().round(2).reset_index()
    st.plotly_chart(px.bar(by_v.melt("vehicle_type", var_name="rater", value_name="avg_rating"),
                           x="vehicle_type", y="avg_rating", color="rater", barmode="group",
                           title="Customer vs driver ratings by vehicle type"), width="stretch")

# ---------- SQL explorer ----------
with tabs[5]:
    st.caption("Results of the project's SQL questions (run against the full dataset, ignoring sidebar filters).")
    queries = parse_named_queries()
    choice = st.selectbox("Question", [t for t, _ in queries])
    sql = dict(queries)[choice]
    st.code(sql, language="sql")
    result = run_query(sql)
    search = st.text_input("Search results")
    if search:
        mask = result.astype(str).apply(lambda col: col.str.contains(search, case=False, regex=False)).any(axis=1)
        result = result[mask]
    st.write(f"{len(result):,} row(s)")
    st.dataframe(result, width="stretch", hide_index=True)
    st.download_button("Download CSV", result.to_csv(index=False), "query_result.csv", "text/csv")

    with st.expander("Run your own (read-only) SQL"):
        custom = st.text_area("SELECT ...", "SELECT vehicle_type, COUNT(*) AS rides FROM ola_rides GROUP BY 1")
        if st.button("Run"):
            if custom.strip().lower().startswith("select"):
                try:
                    st.dataframe(run_query(custom), width="stretch")
                except Exception as e:  # noqa: BLE001
                    st.error(str(e))
            else:
                st.error("Only SELECT statements are allowed.")

# ---------- Power BI ----------
with tabs[6]:
    try:
        secret_url = st.secrets.get("POWERBI_EMBED_URL", "")
    except Exception:  # no secrets.toml present
        secret_url = ""
    url = os.environ.get("POWERBI_EMBED_URL") or secret_url
    url = st.text_input("Power BI 'Publish to web' embed URL", url)
    if url.startswith("https://app.powerbi.com/"):
        components.iframe(url, height=650, scrolling=True)
    else:
        st.info("Publish your report from Power BI (File → Embed report → Publish to web), "
                "then paste the link here or set `POWERBI_EMBED_URL` in `.streamlit/secrets.toml`.")
