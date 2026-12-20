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
