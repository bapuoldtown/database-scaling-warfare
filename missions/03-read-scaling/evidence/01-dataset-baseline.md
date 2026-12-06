# Mission 003.1 — Dataset baseline

## Problem
Determine when a single PostgreSQL node needs read scaling for an order-history service. Proposed design target: 10,000 reads/s, 100 writes/s, API p99 under 100 ms; not measured.

## Actual user-reported SQL results
- `SELECT COUNT(*) FROM lab_orders;`: 1,000,000
- `SELECT COUNT(DISTINCT customer_id) FROM lab_orders;`: 100,000
- `pg_size_pretty(pg_relation_size('lab_orders'))`: 57 MB
- `pg_size_pretty(pg_indexes_size('lab_orders'))`: 99 MB
- `SHOW max_connections;`: 100
- `SHOW shared_buffers;`: 128MB

Indexes reported:
```sql
CREATE UNIQUE INDEX lab_orders_pkey ON public.lab_orders USING btree (order_id);
CREATE INDEX idx_lab_orders_customer_id ON public.lab_orders USING btree (customer_id);
CREATE INDEX idx_orders_created_brin ON public.lab_orders USING brin (created_at);
CREATE INDEX idx_orders_customer_created ON public.lab_orders USING btree (customer_id, created_at DESC);
CREATE INDEX idx_orders_customer_covering ON public.lab_orders USING btree (customer_id, created_at DESC) INCLUDE (amount);
```

## Interpretation
Reported heap plus indexes approximately 156 MB; indexes approximately 1.74x heap. Shared buffers smaller than combined footprint does not establish memory pressure: OS cache and working-set size matter. Connection ceiling is not optimal concurrency. No throughput, latency, CPU, cache hit ratio or saturation measurements yet.

## Next experiment
Validate query plan for customer order history, then measure closed-loop concurrent reads with persistent connections before introducing Redis or replicas.
