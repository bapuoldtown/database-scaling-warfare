# WAL and Group Commit — hands-on evidence

Dedicated to Baba Khatushyam, with the hope that freely shared engineering knowledge helps others learn with confidence.

![WAL and Group Commit](../assets/wal-group-commit.svg)

## Strategy 1 — WAL
With synchronous_commit=on and fsync=on, a normal logged write transaction waits for its required WAL durability before acknowledgement. Modified table and index pages need not be persisted at commit; WAL-before-data ordering and crash recovery preserve correctness. Buffered WAL writes and fdatasync are distinct operations.

Earlier lab measurements (recorded session summary, not a fresh run): one INSERT SELECT of 10,000 rows took 104.989 ms. Instance-wide WAL counter deltas: 1,563,343 bytes, 28 writes, 28 syncs, 3.675 ms write time, 103.115 ms sync time. Average measured write 0.131 ms and sync 3.683 ms. These are aggregate operation timings, not physical device measurements or sustainable capacity. Timing was enabled with track_wal_io_timing. Background activity may contribute.

## Strategy 2 — Group Commit
Independent transactions can share a WAL durability operation when their commit requests overlap. PostgreSQL does not need an intentional delay for this. Unlike application transaction batching, each transaction remains independent.

### Actual configuration output
```text
database_warfare=# SHOW commit_delay;
 commit_delay
--------------
 0
(1 row)

Time: 0.549 ms
database_warfare=# SHOW commit_siblings;
 commit_siblings
-----------------
 5
(1 row)

Time: 0.384 ms
database_warfare=# SHOW wal_sync_method;
 wal_sync_method
-----------------
 fdatasync
(1 row)

Time: 0.297 ms
```
commit_delay=0 means no intentional delay; commit_siblings is relevant to a nonzero delay. fdatasync requests durable file data synchronization.

### Actual tool version
```text
PS> docker exec mbr-pg-durable pgbench --version
pgbench (PostgreSQL) 17.11 (Debian 17.11-1.pgdg12+2)
```

### Reproduce the workload
Use a disposable local lab, not production. Existing table:
```sql
CREATE TABLE IF NOT EXISTS wal_scaling_lab (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 driver_id BIGINT NOT NULL,
 latitude DOUBLE PRECISION,
 longitude DOUBLE PRECISION
);
```
PowerShell (stdin avoids the earlier nested quoting failure):
```powershell
'INSERT INTO wal_scaling_lab (driver_id, latitude, longitude) VALUES (1001, 12.97, 77.59);' | docker exec -i mbr-pg-durable sh -c 'cat > /tmp/group_commit.sql'
docker exec mbr-pg-durable cat /tmp/group_commit.sql
docker exec mbr-pg-durable psql -U postgres -d database_warfare -c "SELECT wal_bytes, wal_write, wal_sync, wal_write_time, wal_sync_time FROM pg_stat_wal;"
docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 1 -j 1 -t 10000 -f /tmp/group_commit.sql -n
```
Capture WAL statistics again after the benchmark. The initial echo-based command failed with cat reporting No such file or directory; the corrected workload subsequently ran successfully.

### Actual single-client benchmark output
```text
pgbench (17.11 (Debian 17.11-1.pgdg12+2))
transaction type: /tmp/group_commit.sql
scaling factor: 1
query mode: simple
number of clients: 1
number of threads: 1
maximum number of tries: 1
number of transactions per client: 10000
number of transactions actually processed: 10000/10000
number of failed transactions: 0 (0.000%)
latency average = 2.800 ms
initial connection time = 4.926 ms
tps = 357.103486 (without initial connection time)
```
Approximate duration: 28 seconds. The single-client workload has little opportunity to group its own commits.

### Next experiment — pending
Capture WAL counters before and after:
```powershell
docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 10 -j 2 -t 1000 -f /tmp/group_commit.sql -n
```
Compare TPS, mean latency, failed transactions and successful transactions divided by delta wal_sync. Single-client WAL counter snapshots have not been supplied; rerun that baseline if necessary. Instance-wide counters are not exact group sizes. Repeat runs with comparable table state and background load for stronger evidence. No measured group commit improvement is claimed yet.

## Interview mental map
- WAL: avoid requiring table/index persistence on the commit path.
- Group Commit: amortize required WAL synchronization across independent transactions.
- Transaction batching: reduce transaction count by grouping operations into one transaction.
- synchronous_commit=off is a different tradeoff: recently acknowledged transactions can be lost after a crash.
- Higher throughput does not necessarily mean lower individual latency. Measure before tuning commit_delay.
- The earlier bulk INSERT and single-row benchmark differ in SQL and transaction overhead; their throughput ratio does not isolate group commit.

Diagram is conceptual, not a trace. Local Docker results are not production capacity guarantees.
