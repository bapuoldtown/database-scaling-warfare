# Transaction batching — actual evidence
Dedicated to Baba Khatushyam.

## Reproduction (PowerShell)
```powershell
$sql = @("BEGIN;")
$sql += (1..100 | ForEach-Object {
    "INSERT INTO wal_scaling_lab (driver_id, latitude, longitude) VALUES (1001, 12.97, 77.59);"
})
$sql += "COMMIT;"
$sql | docker exec -i mbr-pg-durable sh -c 'cat > /tmp/transaction_batch.sql'
docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 1 -j 1 -t 100 -f /tmp/transaction_batch.sql -n
```
## Actual output
```text
pgbench (17.11 (Debian 17.11-1.pgdg12+2))
transaction type: /tmp/transaction_batch.sql
scaling factor: 1
query mode: simple
number of clients: 1
number of threads: 1
maximum number of tries: 1
number of transactions per client: 100
number of transactions actually processed: 100/100
number of failed transactions: 0 (0.000%)
latency average = 37.744 ms
initial connection time = 5.441 ms
tps = 26.494600 (without initial connection time)
```
100 rows per transaction gives 2649.46 rows/s, versus 357.103486 rows/s for the earlier single-client run (7.42x). 10000 rows implied by successful script executions; no independent row count. 100 transactions instead of 10000 (99% fewer). Approximate duration 3.77s versus 28s. No durability settings changed in the supplied commands.

Group commit shares durability operations across independent transactions; batching combines operations into one atomic transaction. Batch size and timeout bound waiting, rollback scope and lock duration. WAL sync deltas were not captured; exact sync savings unknown. Sequential runs, different table state, no repeats or p99. Next: multi-row INSERT and COPY.
