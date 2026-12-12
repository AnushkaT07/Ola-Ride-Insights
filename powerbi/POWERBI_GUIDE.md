# Power BI Dashboard Build Guide

Power BI `.pbix` files can only be authored in Power BI Desktop, so this guide gives you the exact steps,
measures and visuals. Build time: ~30-40 minutes.

## 1. Load data
**Get Data → Text/CSV → `data/ola_clean.csv`** (already cleaned; includes `hour`, `day_of_week`, `month`, `time_of_day`).
Alternative: connect to MySQL (Get Data → MySQL database) if you loaded the data there.
In Power Query confirm types: `date` = Date, `datetime` = Date/Time, `booking_value`, `ride_distance`,
`driver_ratings`, `customer_rating` = Decimal Number.

## 2. DAX measures (create a table `_Measures`)
```DAX
Total Rides       = COUNTROWS(ola_clean)
Successful Rides  = CALCULATE([Total Rides], ola_clean[booking_status] = "Success")
Success Rate      = DIVIDE([Successful Rides], [Total Rides])
Total Revenue     = CALCULATE(SUM(ola_clean[booking_value]), ola_clean[booking_status] = "Success")
Avg Ride Distance = AVERAGE(ola_clean[ride_distance])
Avg Driver Rating = AVERAGE(ola_clean[driver_ratings])
Avg Customer Rating = AVERAGE(ola_clean[customer_rating])
Cancelled Rides   = CALCULATE([Total Rides], ola_clean[booking_status] IN {"Canceled by Customer","Canceled by Driver"})
Cancellation Rate = DIVIDE([Cancelled Rides], [Total Rides])
```

## 3. Pages and visuals (maps to the brief's "Segregation of the views")

| Page | Visual | Type | Fields |
|---|---|---|---|
| **Overall** | Ride Volume Over Time | Line chart | X: `date`, Y: `Total Rides` |
| | Booking Status Breakdown | Donut | Legend: `booking_status`, Values: `Total Rides` |
| | KPI cards | Card ×4 | Total Rides, Success Rate, Total Revenue, Cancellation Rate |
| **Vehicle Type** | Top 5 Vehicle Types by Ride Distance | Bar | Y: `vehicle_type`, X: Sum of `ride_distance`; Filter → Top N = 5 by Sum of `ride_distance` |
| | Avg Customer Rating by Vehicle Type | Clustered column | X: `vehicle_type`, Y: `Avg Customer Rating` |
| **Revenue** | Revenue by Payment Method | Pie/Donut | Legend: `payment_method`, Values: `Total Revenue` (exclude "Not Applicable") |
| | Top 5 Customers by Booking Value | Bar | Y: `customer_id`, X: `Total Revenue`; Top N = 5 |
| | Ride Distance Distribution Per Day | Area/Line | X: `date`, Y: Sum of `ride_distance` |
| **Cancellation** | Cancelled Rides Reasons (Customer) | Bar | Y: `canceled_rides_by_customer`, X: `Total Rides`; filter `booking_status` = Canceled by Customer |
| | Cancelled Rides Reasons (Drivers) | Bar | Y: `canceled_rides_by_driver`, X: `Total Rides`; filter `booking_status` = Canceled by Driver |
| **Ratings** | Driver Ratings Distribution | Column | X: `driver_ratings`, Y: `Total Rides` |
| | Customer Ratings Distribution | Column | X: `customer_rating`, Y: `Total Rides` |
| | Customer vs Driver Ratings | Scatter | X: `Avg Customer Rating`, Y: `Avg Driver Rating`, Details: `vehicle_type` |

## 4. Slicers (sync across all pages: View → Sync slicers)
`date` (Between), `vehicle_type`, `booking_status`, `payment_method`.

## 5. Publish and embed in Streamlit
1. **Home → Publish** to your workspace.
2. In Power BI Service open the report → **File → Embed report → Publish to web (public)**.
3. Copy the link starting `https://app.powerbi.com/view?r=...`.
4. Paste it into the **Power BI** tab of the Streamlit app, or put it in `.streamlit/secrets.toml` as `POWERBI_EMBED_URL`.

> "Publish to web" makes the report publicly accessible - only use it with non-sensitive data.
