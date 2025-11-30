CREATE DATABASE IF NOT EXISTS train_db;
USE train_db;

-- ================================
-- Dimension: Station
-- ================================
CREATE TABLE dim_station (
    station_id INT AUTO_INCREMENT PRIMARY KEY,
    station_name VARCHAR(150) UNIQUE
);

-- ================================
-- Dimension: Railway Lines (IDs instead of names)
-- ================================
CREATE TABLE dim_railway_lines (
    line_id INT AUTO_INCREMENT PRIMARY KEY,

    departure_station_id INT NOT NULL,
    arrival_station_id INT NOT NULL,

    UNIQUE (departure_station_id, arrival_station_id),

    FOREIGN KEY (departure_station_id) REFERENCES dim_station(station_id),
    FOREIGN KEY (arrival_station_id) REFERENCES dim_station(station_id)
);

-- ================================
-- Dimension: Date
-- ================================
CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE,
    year INT,
    month INT,
    day INT,
    weekday_name VARCHAR(20)
);

-- ================================
-- Dimension: Ticket Types
-- ================================
CREATE TABLE dim_ticket (
    ticket_id INT AUTO_INCREMENT PRIMARY KEY,
    purchase_type VARCHAR(50),
    railcard VARCHAR(50),
    ticket_class VARCHAR(50),
    ticket_type VARCHAR(50)
);

-- ================================
-- FACT TABLE
-- ================================
CREATE TABLE fact_journey (
    fact_id INT AUTO_INCREMENT PRIMARY KEY,

    purchase_date_key INT,
    journey_date_key INT,
    ticket_id INT,
    line_id INT,

    payment_method VARCHAR(50),
    refund_request VARCHAR(10),
    reason_for_delay VARCHAR(255),

    time_of_purchase TIME,
    departure_time TIME,
    arrival_time TIME,
    actual_arrival_time TIME,

    price DECIMAL(10,2),
    journey_status VARCHAR(50),

    FOREIGN KEY (purchase_date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (journey_date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (ticket_id) REFERENCES dim_ticket(ticket_id),
    FOREIGN KEY (line_id) REFERENCES dim_railway_lines(line_id)
);
