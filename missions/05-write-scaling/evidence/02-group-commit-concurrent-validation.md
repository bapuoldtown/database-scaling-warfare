# Group Commit — concurrent validation
Dedicated to Baba Khatushyam.

See [initial lab](01-wal-and-group-commit.md) and [diagram](../assets/wal-group-commit.svg).

## Actual output
```text
PS> docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "SELECT wal_write, wal_sync, wal_write_time, wal_sync_time FROM pg_stat_wal;"
 wal_write | wal_sync | wal_write_time | wal_sync_time
-----------+----------+----------------+---------------
     10678 |    10678 |        345.548 |     24423.808
(1 row)

PS> docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 10 -j 2 -t 1000 -f /tmp/group_commit.sql -n
pgbench (17.11 (Debian 17.11-1.pgdg12+2))
transaction type: /tmp/group_commit.sql
scaling factor: 1
query mode: simple
number of clients: 10
number of threads: 2
maximum number of tries: 1
number of transactions per client: 1000
number of transactions actually processed: 10000/10000
number of failed transactions: 0 (0.000%)
latency average = 5.026 ms
initial connection time = 24.953 ms
tps = 1989.536233 (without initial connection time)

PS> docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "SELECT wal_write, wal_sync, wal_write_time, wal_sync_time FROM pg_stat_wal;"
 wal_write | wal_sync | wal_write_time | wal_sync_time
-----------+----------+----------------+---------------
     12722 |    12722 |        459.519 |     29159.198
(1 row)
```
## Interpretation
Single client: 357.103486 TPS, 2.800 ms mean latency. Ten clients: 1989.536233 TPS, 5.026 ms mean latency. Both completed 10000 transactions with zero failures. Throughput ratio 5.57; latency increased 79.5%. WAL delta 2044 writes and syncs, 113.971 ms write time and 4735.390 ms sync time. Ratio 4.89 successful transactions per observed sync; mean sync time 2.317 ms. Consistent with group commit under the previously checked synchronous durability settings. Counters include background activity; not an exact group size. Single-client WAL deltas unavailable, table state and benchmark threads differ, no repeated trials or p99. Do not attribute all improvement to group commit or extrapolate production capacity.

Strategy 2 complete at interview depth; next transaction batching.
