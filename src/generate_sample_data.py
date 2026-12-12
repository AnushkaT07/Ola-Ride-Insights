"""Generate a SYNTHETIC dataset with the same columns as the OLA dataset.

Only for testing the pipeline when the real file is unavailable.
Replace data/OLA_DataSet.csv with the real dataset for actual analysis.
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 20000
VEHICLES = ["Auto", "Go Mini", "Go Sedan", "Bike", "Prime Sedan", "Prime SUV", "eBike", "Prime Plus", "Uber XL"]
PAYMENTS = ["UPI", "Cash", "Credit Card", "Debit Card", "Uber Wallet"]
CUST_REASONS = ["Wrong Address", "Change of plans", "Driver is not moving towards pickup location",
                "Driver asked to cancel", "AC is not working"]
DRV_REASONS = ["Personal & Car related issues", "Customer related issue",
               "More than permitted people in there", "The customer was coughing/sick"]
INC_REASONS = ["Vehicle Breakdown", "Customer Demand", "Other Issue"]

dates = pd.to_datetime("2024-07-01") + pd.to_timedelta(rng.integers(0, 31, N), unit="D")
offsets = pd.to_timedelta(rng.integers(0, 24, N), unit="h") + pd.to_timedelta(rng.integers(0, 60, N), unit="m")
status = rng.choice(["Success", "Canceled by Customer", "Canceled by Driver", "Driver Not Found"],
                    N, p=[0.62, 0.19, 0.08, 0.11])

df = pd.DataFrame({
    "Date": dates.strftime("%Y-%m-%d"),
    "Time": (pd.Timestamp("2000-01-01") + offsets).strftime("%H:%M:%S"),
    "Booking_ID": ['"CNR%07d"' % i for i in rng.permutation(N) + 1000000],
    "Booking_Status": status,
    "Customer_ID": ['"CID%07d"' % i for i in rng.integers(1, 4000, N)],
    "Vehicle_Type": rng.choice(VEHICLES, N),
    "Pickup_Location": rng.choice(["Connaught Place", "Dwarka", "Saket", "Noida", "Gurgaon", "Karol Bagh"], N),
    "Drop_Location": rng.choice(["Rohini", "Vasant Kunj", "Lajpat Nagar", "Janakpuri", "Okhla", "Pitampura"], N),
    "V_TAT": rng.integers(2, 20, N).astype(float),
    "C_TAT": rng.integers(5, 40, N).astype(float),
})
ok = (df.Booking_Status == "Success").to_numpy()
df["Canceled_Rides_by_Customer"] = np.where(status == "Canceled by Customer", rng.choice(CUST_REASONS, N), "null")
df["Canceled_Rides_by_Driver"] = np.where(status == "Canceled by Driver", rng.choice(DRV_REASONS, N), "null")
inc = ok & (rng.random(N) < 0.06)
df["Incomplete_Rides"] = np.where(ok, np.where(inc, "Yes", "No"), "null")
df["Incomplete_Rides_Reason"] = np.where(inc, rng.choice(INC_REASONS, N), "null")
df["Booking_Value"] = np.where(ok, rng.gamma(2.5, 180, N).round(0), np.nan)
df["Payment_Method"] = np.where(ok, rng.choice(PAYMENTS, N, p=[.45, .24, .1, .11, .1]), "null")
df["Ride_Distance"] = np.where(ok, rng.gamma(2.2, 10, N).round(2), np.nan)
df["Driver_Ratings"] = np.where(ok, rng.choice([3.0, 3.5, 4.0, 4.5, 5.0], N, p=[.1, .15, .3, .25, .2]), np.nan)
df["Customer_Rating"] = np.where(ok, rng.choice([3.0, 3.5, 4.0, 4.5, 5.0], N, p=[.1, .15, .3, .25, .2]), np.nan)

out = Path(__file__).resolve().parents[1] / "data" / "OLA_DataSet.csv"
df.to_csv(out, index=False)
print(f"Wrote synthetic sample: {out} ({len(df):,} rows)")
