-- PostgreSQL reference schema. Apply with a migration tool in production.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE organizations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(160) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE branches (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name VARCHAR(120) NOT NULL,
  timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
  address TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (organization_id, name)
);
CREATE TABLE services (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  branch_id UUID NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  name VARCHAR(120) NOT NULL,
  duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 1 AND 480),
  price_cents INTEGER CHECK (price_cents >= 0),
  active BOOLEAN NOT NULL DEFAULT true
);
CREATE TABLE staff_members (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  branch_id UUID NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  auth_subject VARCHAR(180) NOT NULL UNIQUE,
  display_name VARCHAR(120) NOT NULL,
  role VARCHAR(24) NOT NULL CHECK (role IN ('owner','admin','staff')),
  active BOOLEAN NOT NULL DEFAULT true
);
CREATE TABLE queue_tickets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  branch_id UUID NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  service_id UUID NOT NULL REFERENCES services(id),
  ticket_number VARCHAR(20) NOT NULL,
  customer_name VARCHAR(80) NOT NULL,
  phone VARCHAR(30),
  status VARCHAR(20) NOT NULL CHECK (status IN ('waiting','called','serving','completed','skipped','cancelled')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  called_at TIMESTAMPTZ,
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  UNIQUE (branch_id, ticket_number)
);
CREATE INDEX queue_active_order ON queue_tickets(branch_id, created_at)
  WHERE status IN ('waiting','called','serving');
CREATE INDEX queue_service_day ON queue_tickets(branch_id, service_id, created_at);
CREATE UNIQUE INDEX one_serving_ticket_per_branch ON queue_tickets(branch_id) WHERE status = 'serving';
CREATE TABLE appointments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  branch_id UUID NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  service_id UUID NOT NULL REFERENCES services(id),
  customer_name VARCHAR(80) NOT NULL,
  phone VARCHAR(30),
  starts_at TIMESTAMPTZ NOT NULL,
  ends_at TIMESTAMPTZ NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'booked' CHECK (status IN ('booked','checked_in','completed','cancelled','no_show')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (ends_at > starts_at)
);
CREATE INDEX appointments_branch_time ON appointments(branch_id, starts_at);
