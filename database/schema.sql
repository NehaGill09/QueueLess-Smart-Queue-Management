-- Schema mirrors backend/app/database.py. PostgreSQL deployment schema.
CREATE TABLE branches (
  id VARCHAR(60) PRIMARY KEY,
  name VARCHAR(120) NOT NULL
);
CREATE TABLE services (
  id VARCHAR(60) PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 1 AND 480),
  price INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE staff_users (
  id VARCHAR(36) PRIMARY KEY,
  email VARCHAR(254) NOT NULL UNIQUE,
  full_name VARCHAR(100) NOT NULL,
  password_hash VARCHAR(256) NOT NULL,
  role VARCHAR(20) NOT NULL CHECK (role IN ('admin','staff')),
  active BOOLEAN NOT NULL DEFAULT true,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX staff_users_email ON staff_users(email);
CREATE TABLE queue_tickets (
  id VARCHAR(36) PRIMARY KEY,
  number VARCHAR(20) NOT NULL,
  customer_name VARCHAR(80) NOT NULL,
  service_id VARCHAR(60) NOT NULL REFERENCES services(id),
  branch_id VARCHAR(60) NOT NULL REFERENCES branches(id),
  status VARCHAR(20) NOT NULL CHECK (status IN ('waiting','called','serving','completed','skipped','cancelled')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  phone VARCHAR(30)
);
CREATE INDEX queue_active_order ON queue_tickets(branch_id, created_at)
  WHERE status IN ('waiting','called','serving');
CREATE TABLE appointments (
  id VARCHAR(36) PRIMARY KEY,
  customer_name VARCHAR(80) NOT NULL,
  service_id VARCHAR(60) NOT NULL REFERENCES services(id),
  branch_id VARCHAR(60) NOT NULL REFERENCES branches(id),
  starts_at TIMESTAMPTZ NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'booked',
  phone VARCHAR(30)
);
CREATE INDEX appointments_branch_time ON appointments(branch_id, starts_at);
