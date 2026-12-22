# Sharding — shard key selection

Three local PostgreSQL containers, ports 5601–5603, identical location_events tables. User reported successful setup. Run from labs/write-scaling/sharding-warfare: `uv run python router.py`. The experiment inserts one event per sequential driver ID 1–10000, assigning first 8000 to Bengaluru, next 1500 Mumbai, remaining 500 Delhi. Region directory maps cities to shards 0–2; driver routing uses driver_id % 3. Each run truncates disposable lab tables and inserts batches sequentially.

## Actual output
```text
Strategy: REGION
Shard 0: 8000 records
Shard 1: 1500 records
Shard 2: 500 records
Total: 10000

Strategy: DRIVER
Shard 0: 3333 records
Shard 1: 3334 records
Shard 2: 3333 records
Total: 10000
```

Largest shard share 80% → 33.34%; largest/smallest ratio 16 → 3334/3333. Largest count reduced 58.325%. Region placement supports locality but can skew; driver placement spreads these sequential IDs but city queries fan out. Modulo routing changes when shard count changes. Counts do not establish throughput, latency, global uniqueness, or arbitrary workload balance. Containers share physical laptop resources. No migration yet.
