# Ola Ride Insights

End-to-end analytics project: **data cleaning → SQL insights → Power BI dashboard → Streamlit app**.

## Project structure
```
ola_ride_insights/
├── app.py                      # Streamlit app (dashboard, SQL explorer, Power BI embed)
├── requirements.txt
├── data/
│   └── OLA_DataSet.csv         # raw data (put the real dataset here)
├── src/
│   ├── clean_data.py           # cleaning + feature engineering -> ola_clean.csv + ola.db
│   └── generate_sample_data.py # synthetic data for testing only
├── sql/queries.sql             # the 10 SQL questions (SQLite & MySQL compatible)
├── powerbi/POWERBI_GUIDE.md    # step-by-step dashboard build, DAX measures
└── .streamlit/secrets.toml.example
```

## Quick start
```bash
pip install -r requirements.txt

# 1. Download the dataset from the project link and save it as data/OLA_DataSet.csv
#    (no dataset handy? run:  python src/generate_sample_data.py  for synthetic test data)

# 2. Clean data and build the database
python src/clean_data.py

# 3. Launch the app
streamlit run app.py
```

## What the cleaning step does
- Standardises column names to snake_case; strips whitespace and stray quotes from IDs
- Converts the text `"null"` to real missing values; removes duplicate bookings
- Parses dates/times into a `datetime`; casts numeric columns
- Leaves fare/rating/distance as NULL for non-completed rides (imputing would distort averages)
- Labels missing reason / payment fields as `Not Applicable`
- Adds `hour`, `day_of_week`, `month`, `time_of_day`, `is_success`, `speed_per_min`

## Expected columns
`Date, Time, Booking_ID, Booking_Status, Customer_ID, Vehicle_Type, Pickup_Location, Drop_Location, V_TAT, C_TAT,
Canceled_Rides_by_Customer, Canceled_Rides_by_Driver, Incomplete_Rides, Incomplete_Rides_Reason, Booking_Value,
Payment_Method, Ride_Distance, Driver_Ratings, Customer_Rating`

## Using MySQL instead of SQLite
Load `data/ola_clean.csv` into a table named `ola_rides` (MySQL Workbench → Table Data Import Wizard) and run
`sql/queries.sql` as-is; connect Power BI via *Get Data → MySQL*.

## Deploy the Streamlit app
Push to GitHub (commit `data/ola.db` or run `clean_data.py` in a build step), then deploy on
[Streamlit Community Cloud](https://streamlit.io/cloud) with `app.py` as the entry point.

## Business insights to present
Fill these in from the real data: peak demand hours, vehicle types with highest distance/revenue, top cancellation
reasons (customer vs driver), payment-method mix (UPI share), rating gaps by vehicle type, and high-value customers.
