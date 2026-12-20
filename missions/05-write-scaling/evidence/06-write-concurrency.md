# Strategies 7–8 — Write concurrency baseline

Observed PostgreSQL settings: max_connections=100, shared_buffers=128MB, synchronous_commit=on; pg_stat_activity count=15 (includes possible background processes). Table concurrency_lab created with BIGINT identity PK, driver_id BIGINT NOT NULL, latitude and longitude DOUBLE PRECISION.

Workload: `INSERT INTO concurrency_lab (driver_id, latitude, longitude) VALUES (1001, 12.97, 77.59);` in /tmp/concurrency.sql. pgbench 17.11, simple query mode, one thread, max tries 1, 10 seconds per run, persistent connections, `pgbench -U postgres -d database_warfare -c <clients> -j 1 -T 10 -P 5 -n -f /tmp/concurrency.sql`.

| Clients | Successful tx | Failed | TPS excluding initial connect | Avg ms | Stddev ms | Initial connection ms |
|---:|---:|---:|---:|---:|---:|---:|
|1|2340|0|234.029183|4.271|3.252|5.821|
|5|5513|0|552.104361|8.990|3.378|32.745|
|10|10638|0|1069.674115|9.257|5.088|64.621|
|20|22191|0|2234.095247|8.770|2.921|108.488|
|50|50161|0|5246.524195|9.280|3.944|492.303|

Total successful transactions 90843. Throughput at 50 clients is 22.42x the single-client run, average latency 2.17x. No saturation demonstrated within tested range. Overlapping work and group commit are plausible contributors, not measured attribution. Sequential short closed-loop runs, growing table, varying cache/checkpoint state, one load-generator thread, no p99 or resource utilization measurements; cannot establish sustainable capacity or optimal pool size. Initial connection time is aggregate setup, not per-connection latency. Pooling itself not tested yet. Next compare persistent vs reconnect-per-transaction at fixed concurrency, then bounded application pool.

## Connection reuse experiment

Same script, 10 clients, one thread, 10 seconds, pgbench 17.11. Reconnect run uses -C; persistent run omits -C.

| Mode | Successful | Failed | TPS | Average latency ms | Connection timing |
|---|---:|---:|---:|---:|---|
| Reconnect per transaction | 1422 | 0 | 142.053585 | 70.396 | Average connection 6.862 ms |
| Persistent | 11042 | 0 | 1107.865373 | 9.026 | Initial aggregate connection 52.216 ms |

Observed 7.80x TPS and 87.18% lower average latency with persistent connections. Reconnect TPS includes reconnection time; persistent TPS excludes initial connection time. Connection timing metrics differ in scope. Connection churn may create additional contention; individual costs not isolated. Short sequential local runs, no repetitions, p99, resource metrics or actual application pool yet. Next demonstrate a bounded Python psycopg pool. No optimal concurrency limit established.
