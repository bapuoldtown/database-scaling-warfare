# Python connectivity validation

## Problem
Eliminate authentication, network and SQL errors before concurrent load testing.

## Actual evidence
```text
docker port mbr-pg-durable 5432
127.0.0.1:5544

uv run python test_connection.py
PostgreSQL password:
Connection successful!
Rows returned: 10
```

The test uses psycopg, database database_warfare, user postgres, autocommit and a parameterized order-history query for customer 50000. Password entered interactively, not recorded.

## Validation boundary
Connectivity and query execution succeeded. No throughput, latency or concurrency measurements yet. Next: single-client baseline with persistent connection and random customer IDs.
