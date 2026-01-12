-- PostgreSQL schema for YumBot (create these in pgAdmin or psql)

-- Users table
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  full_name VARCHAR(255) NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL,
  dp VARCHAR(1024),
  reset_otp VARCHAR(20),
  reset_otp_expiry TIMESTAMP
);

-- Menu table
CREATE TABLE IF NOT EXISTS menu (
  id SERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  price NUMERIC(10,2) NOT NULL
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
  id SERIAL PRIMARY KEY,
  order_id VARCHAR(50) UNIQUE NOT NULL,
  food_name VARCHAR(255) NOT NULL,
  quantity INTEGER NOT NULL,
  location VARCHAR(255),
  user_email VARCHAR(255),
  status VARCHAR(50) DEFAULT 'Pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example data (optional)
INSERT INTO menu (name, price) VALUES
  ('Chicken Biryani', 350.00),
  ('Veg Burger', 120.00),
  ('French Fries', 80.00)
ON CONFLICT DO NOTHING;
