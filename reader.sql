-- Lock 2: a role that can only read.
CREATE ROLE pulse_reader LOGIN PASSWORD 'reader';
ALTER ROLE pulse_reader SET default_transaction_read_only = on;
ALTER ROLE pulse_reader SET statement_timeout = '5s';

\connect acme
GRANT USAGE ON SCHEMA public TO pulse_reader;
GRANT SELECT ON users, apps, sessions TO pulse_reader;

\connect globex
GRANT USAGE ON SCHEMA public TO pulse_reader;
GRANT SELECT ON users, apps, sessions TO pulse_reader;