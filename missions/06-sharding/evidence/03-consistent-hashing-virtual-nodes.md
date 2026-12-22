# Consistent hashing and virtual nodes

Run `uv run python consistent_hash.py` in labs/write-scaling/sharding-warfare. SHA-256 hashes driver IDs 1–10000 and node labels `shardN:i`; sorted positions and bisect_left implement clockwise successor lookup with wraparound. Existing positions remain unchanged when shard3 joins.

## Observed results

| Virtual nodes per shard | Before (S0,S1,S2) | After (S0,S1,S2,S3) | Remapped | Unchanged |
|---|---|---|---:|---:|
| 1 | 1173,5212,3615 | 1173,5212,79,3536 | 3536 (35.36%) | 6464 |
| 100 | 3041,3379,3580 | 2451,2663,2580,2306 | 2306 (23.06%) | 7694 |

Modulo baseline: 7499 (74.99%) remapped. 100 virtual nodes reduce remapped keys by 5193 (69.25% relative). Post-expansion max/min ratio improves from 5212/79=65.97 to 2663/2306=1.15. New shard acquires 590,716,1000 keys respectively from old shards with 100 virtual nodes; with one position it acquires 3536 solely from shard2. Ideal equal ownership after expansion is 25%, not guaranteed. Virtual nodes are logical positions pointing to existing physical databases, not additional processes or physical partitions.

## Limitations
Routing simulation only; no actual PostgreSQL records migrated, no throughput or latency measured. One deterministic hash/key population and node naming scheme, not a general guarantee. Key balance is not request-rate balance. More positions add metadata and range fragmentation. Migration needs safe copy, validation, routing cutover and cleanup; concurrent writes require additional coordination.
