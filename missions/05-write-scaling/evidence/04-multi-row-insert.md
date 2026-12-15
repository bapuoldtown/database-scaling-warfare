# Multi-row INSERT — evidence
Dedicated to Baba Khatushyam.

```powershell
$values = (1..100 | ForEach-Object {
    "(1001, 12.97, 77.59)"
}) -join ","
$sql = "INSERT INTO wal_scaling_lab (driver_id, latitude, longitude) VALUES $values;"
$sql | docker exec -i mbr-pg-durable sh -c 'cat > /tmp/bulk_insert.sql'
docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 1 -j 1 -t 100 -f /tmp/bulk_insert.sql -n
```
Actual output:
```text
pgbench (17.11 (Debian 17.11-1.pgdg12+2))
transaction type: /tmp/bulk_insert.sql
scaling factor: 1
query mode: simple
number of clients: 1
number of threads: 1
maximum number of tries: 1
number of transactions per client: 100
number of transactions actually processed: 100/100
number of failed transactions: 0 (0.000%)
latency average = 5.561 ms
initial connection time = 5.697 ms
tps = 179.818276 (without initial connection time)
```
17981.8276 rows/s implied by 100 rows per transaction. 6.79x versus separate INSERT statements in batched transactions, 50.35x versus original single-row single-client baseline. 100 INSERT statements rather than 10000, same 100 transactions as batching. Reduces per-statement and communication overhead. Sequential runs with growing table, no repeats, independent row count, WAL deltas or p99. No durability configuration changes in supplied commands. COPY validation pending.
