-- BascoTech Transport System: project domain schema snapshot.
-- MySQL 8.0+, InnoDB, utf8mb4. No passenger data is included.
-- Django's auth, permission, session, and migration tables are managed by
-- `python manage.py migrate` and are intentionally outside this domain export.
-- Table and column names follow Django's default MySQL naming convention.

CREATE DATABASE IF NOT EXISTS bascodetech_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bascodetech_db;

CREATE TABLE IF NOT EXISTS accounts_user (
  id BIGINT NOT NULL AUTO_INCREMENT,
  password VARCHAR(128) NOT NULL,
  last_login DATETIME(6) NULL,
  is_superuser TINYINT(1) NOT NULL DEFAULT 0,
  username VARCHAR(150) NOT NULL,
  first_name VARCHAR(150) NOT NULL DEFAULT '',
  last_name VARCHAR(150) NOT NULL DEFAULT '',
  is_staff TINYINT(1) NOT NULL DEFAULT 0,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  date_joined DATETIME(6) NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  email VARCHAR(254) NOT NULL,
  phone VARCHAR(20) NOT NULL,
  role VARCHAR(15) NOT NULL DEFAULT 'PASSENGER',
  PRIMARY KEY (id),
  UNIQUE KEY accounts_user_username_uniq (username),
  UNIQUE KEY accounts_user_email_uniq (email),
  KEY accounts_user_email_idx (email),
  KEY accounts_user_username_idx (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS transport_route (
  id BIGINT NOT NULL AUTO_INCREMENT,
  origin VARCHAR(100) NOT NULL,
  destination VARCHAR(100) NOT NULL,
  duration_estimate VARCHAR(50) NOT NULL,
  description LONGTEXT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY transport_route_origin_destination_uniq (origin, destination),
  KEY transport_route_origin_idx (origin),
  KEY transport_route_destination_idx (destination)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS transport_bus (
  id BIGINT NOT NULL AUTO_INCREMENT,
  name_or_plate VARCHAR(100) NOT NULL,
  bus_type VARCHAR(20) NOT NULL DEFAULT 'STANDARD',
  total_seats INT UNSIGNED NOT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (id),
  UNIQUE KEY transport_bus_name_or_plate_uniq (name_or_plate)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS transport_schedule (
  id BIGINT NOT NULL AUTO_INCREMENT,
  departure_date DATE NOT NULL,
  departure_time TIME(6) NOT NULL,
  fare DECIMAL(10,2) NOT NULL,
  status VARCHAR(15) NOT NULL DEFAULT 'SCHEDULED',
  bus_id BIGINT NOT NULL,
  route_id BIGINT NOT NULL,
  PRIMARY KEY (id),
  KEY transport_schedule_bus_idx (bus_id),
  KEY transport_schedule_route_idx (route_id),
  KEY transport_schedule_departure_idx (departure_date, departure_time),
  CONSTRAINT transport_schedule_bus_fk FOREIGN KEY (bus_id)
    REFERENCES transport_bus (id) ON DELETE CASCADE,
  CONSTRAINT transport_schedule_route_fk FOREIGN KEY (route_id)
    REFERENCES transport_route (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings_booking (
  id BIGINT NOT NULL AUTO_INCREMENT,
  booking_ref VARCHAR(12) NOT NULL,
  seats_booked INT UNSIGNED NOT NULL,
  total_amount DECIMAL(10,2) NOT NULL,
  status VARCHAR(15) NOT NULL DEFAULT 'CONFIRMED',
  payment_status VARCHAR(15) NOT NULL DEFAULT 'PAID',
  booked_at DATETIME(6) NOT NULL,
  passenger_id BIGINT NOT NULL,
  schedule_id BIGINT NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY bookings_booking_ref_uniq (booking_ref),
  KEY bookings_booking_passenger_idx (passenger_id),
  KEY bookings_booking_schedule_idx (schedule_id),
  KEY bookings_booking_booked_at_idx (booked_at),
  CONSTRAINT bookings_booking_passenger_fk FOREIGN KEY (passenger_id)
    REFERENCES accounts_user (id) ON DELETE CASCADE,
  CONSTRAINT bookings_booking_schedule_fk FOREIGN KEY (schedule_id)
    REFERENCES transport_schedule (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings_seatreservation (
  id BIGINT NOT NULL AUTO_INCREMENT,
  seat_number INT UNSIGNED NOT NULL,
  booking_id BIGINT NOT NULL,
  schedule_id BIGINT NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY unique_schedule_seat_reservation (schedule_id, seat_number),
  UNIQUE KEY unique_booking_seat_reservation (booking_id, seat_number),
  KEY bookings_seatreservation_booking_idx (booking_id),
  KEY bookings_seatreservation_schedule_idx (schedule_id),
  CONSTRAINT bookings_seatreservation_booking_fk FOREIGN KEY (booking_id)
    REFERENCES bookings_booking (id) ON DELETE CASCADE,
  CONSTRAINT bookings_seatreservation_schedule_fk FOREIGN KEY (schedule_id)
    REFERENCES transport_schedule (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings_passengerdetail (
  id BIGINT NOT NULL AUTO_INCREMENT,
  full_name VARCHAR(150) NOT NULL,
  phone VARCHAR(20) NOT NULL,
  email VARCHAR(254) NULL,
  booking_id BIGINT NOT NULL,
  PRIMARY KEY (id),
  KEY bookings_passengerdetail_booking_idx (booking_id),
  CONSTRAINT bookings_passengerdetail_booking_fk FOREIGN KEY (booking_id)
    REFERENCES bookings_booking (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
