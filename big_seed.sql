-- C5: make acme big. 2,000 more workers and 2 million sessions over 2 years.
INSERT INTO users (name) SELECT 'worker_' || g FROM generate_series(1, 2000) g;

INSERT INTO sessions (user_id, app_id, started_at, ended_at)
SELECT ids.a[1 + floor(random() * cardinality(ids.a))::int],
       1 + floor(random() * 4)::int,
       x.t,
       x.t + (30 + random() * 120) * interval '1 minute'
FROM (SELECT array_agg(id) AS a FROM users) ids,
     (SELECT now() - random() * interval '730 days' AS t
      FROM generate_series(1, 2000000)) x;

ANALYZE;