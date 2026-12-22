# Physical shard migration — Mission 006

Dedicated to Lord Khatu Shyam.

## Actual evidence
Four local PostgreSQL 17 containers, ports 5601–5604. Initial three-shard consistent hashing placement with 100 virtual nodes per shard: 3041,3379,3580 records. Fourth container started and accepted connections; location_events table created.

`uv run python migration.py`
```text
Shard 0 -> Shard 3: 590 records validated
Shard 1 -> Shard 3: 716 records validated
Shard 2 -> Shard 3: 1000 records validated

Total copied: 2306
Migration copy successful
Original records preserved
```

`uv run python cleanup.py`
```text
Shard 0: 590 obsolete records removed
Shard 1: 716 obsolete records removed
Shard 2: 1000 obsolete records removed
Shard 0: 2451 records
Shard 1: 2663 records
Shard 2: 2580 records
Shard 3: 2306 records

Total unique records: 10000
Duplicate records: 0
Missing records: 0
Incorrect shard placement: 0
SHARD MIGRATION SUCCESSFUL
```

## Mechanism
Compute old and new rings; copy changed owners preserving event IDs and timestamps; compare complete copied rows; commit destination; prepare new routing configuration; verify destination copies before deleting old copies; validate global event ID set, uniqueness, counts and new ring ownership. 23.06% moved, 76.94% unchanged. Compared with modulo simulation (74.99% remapped), 69.25% fewer keys require movement.

## Limitations
Offline teaching lab assumes writes paused; no live router cutover independently verified. Do not rerun destructive router.py seeding script. Cleanup commits per shard, not atomically across shards. No concurrent writes, failure injection, throughput, latency or online migration measured. Hot shard mitigation and routing architecture covered conceptually. Production requires coordinated routing versions, concurrent change capture or write fencing, recovery and monitoring.

## Interview takeaway
Sharding adds capacity; consistent hashing limits remapping; virtual nodes improve ownership balance; migration physically relocates affected records. VNodes do not solve a single hot key or add hardware capacity.
