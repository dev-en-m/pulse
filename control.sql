-- C14: a separate database for billing. Tenant databases never hold credits.
CREATE DATABASE pulse_control;
\connect pulse_control

CREATE TABLE accounts (
  tenant  text PRIMARY KEY,
  balance integer NOT NULL CHECK (balance >= 0)
);
CREATE TABLE holds (
  id         bigserial PRIMARY KEY,
  tenant     text NOT NULL REFERENCES accounts(tenant),
  amount     integer NOT NULL CHECK (amount > 0),
  status     text NOT NULL DEFAULT 'reserved' CHECK (status IN ('reserved', 'committed', 'released')),
  created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO accounts VALUES ('acme', 100), ('globex', 100);

-- Only the billing role can change credits. pulse_reader cannot even connect here.
CREATE ROLE pulse_billing LOGIN PASSWORD 'billing';
GRANT SELECT, UPDATE ON accounts TO pulse_billing;
GRANT SELECT, INSERT, UPDATE ON holds TO pulse_billing;
GRANT USAGE ON SEQUENCE holds_id_seq TO pulse_billing;
REVOKE CONNECT ON DATABASE pulse_control FROM PUBLIC;
GRANT CONNECT ON DATABASE pulse_control TO pulse_billing;