"""Given: the report SQL, shared by both versions. 90 days of sessions, one row each."""
URL = "postgresql://pulse_reader:reader@localhost:5432/acme"
SQL = """
SELECT u.name, s.started_at::date AS day,
       EXTRACT(EPOCH FROM s.ended_at - s.started_at) / 3600 AS hours
FROM sessions s JOIN users u ON u.id = s.user_id
WHERE s.started_at >= CURRENT_DATE - 90
"""