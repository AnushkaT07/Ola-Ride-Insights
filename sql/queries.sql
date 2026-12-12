-- OLA Ride Insights - SQL queries (table: ola_rides)
-- Written to run on both SQLite and MySQL.
-- MySQL users: CREATE TABLE from data/ola_clean.csv, then run these unchanged.

-- 1. Retrieve all successful bookings
SELECT * FROM ola_rides WHERE booking_status = 'Success';

-- 2. Average ride distance for each vehicle type
SELECT vehicle_type, ROUND(AVG(ride_distance), 2) AS avg_ride_distance
FROM ola_rides
WHERE ride_distance IS NOT NULL
GROUP BY vehicle_type
ORDER BY avg_ride_distance DESC;

-- 3. Total number of cancelled rides by customers
SELECT COUNT(*) AS cancelled_by_customers
FROM ola_rides WHERE booking_status = 'Canceled by Customer';

-- 4. Top 5 customers who booked the highest number of rides
SELECT customer_id, COUNT(*) AS total_rides
FROM ola_rides
GROUP BY customer_id
ORDER BY total_rides DESC, customer_id
LIMIT 5;

-- 5. Rides cancelled by drivers due to personal and car-related issues
SELECT COUNT(*) AS driver_cancel_personal_car
FROM ola_rides
WHERE booking_status = 'Canceled by Driver'
  AND canceled_rides_by_driver LIKE 'Personal%Car%';

-- 6. Max and min driver ratings for Prime Sedan bookings
SELECT MAX(driver_ratings) AS max_driver_rating, MIN(driver_ratings) AS min_driver_rating
FROM ola_rides
WHERE vehicle_type = 'Prime Sedan' AND driver_ratings IS NOT NULL;

-- 7. All rides where payment was made using UPI
SELECT * FROM ola_rides WHERE payment_method = 'UPI';

-- 8. Average customer rating per vehicle type
SELECT vehicle_type, ROUND(AVG(customer_rating), 2) AS avg_customer_rating
FROM ola_rides
WHERE customer_rating IS NOT NULL
GROUP BY vehicle_type
ORDER BY avg_customer_rating DESC;

-- 9. Total booking value of successfully completed rides
SELECT ROUND(SUM(booking_value), 2) AS total_booking_value
FROM ola_rides WHERE booking_status = 'Success';

-- 10. All incomplete rides along with the reason
SELECT booking_id, customer_id, vehicle_type, incomplete_rides_reason
FROM ola_rides
WHERE incomplete_rides = 'Yes';
