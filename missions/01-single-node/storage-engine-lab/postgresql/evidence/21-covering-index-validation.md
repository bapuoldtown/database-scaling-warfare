# Experiment 002.9.2 — Covering index validation

```sql
CREATE INDEX idx_orders_customer_covering ON lab_orders(customer_id, created_at DESC) INCLUDE (amount);
EXPLAIN (ANALYZE, BUFFERS) SELECT customer_id, created_at, amount FROM lab_orders WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 5;
```
Actual learner output:
```text
CREATE INDEX
 Limit  (cost=0.42..2.51 rows=5 width=20) (actual time=0.113..0.114 rows=5 loops=1)
   Buffers: shared hit=1 read=3
   ->  Index Only Scan using idx_orders_customer_covering on lab_orders  (cost=0.42..4.60 rows=10 width=20) (actual time=0.112..0.113 rows=5 loops=1)
         Index Cond: (customer_id = 50000)
         Heap Fetches: 0
         Buffers: shared hit=1 read=3
 Planning:
   Buffers: shared hit=22 read=1
 Planning Time: 0.204 ms
 Execution Time: 0.180 ms
```
```sql
SELECT indexrelname, pg_size_pretty(pg_relation_size(indexrelid)) AS size FROM pg_stat_user_indexes WHERE indexrelname IN ('idx_orders_customer_created','idx_orders_customer_covering');
```
```text
         indexrelname         | size
------------------------------+-------
 idx_orders_customer_created  | 30 MB
 idx_orders_customer_covering | 39 MB
(2 rows)
```

| Metric | Composite baseline | Covering |
|---|---:|---:|
| Execution ms | 0.145 | 0.180 |
| Shared hits | 8 | 1 |
| Shared reads | 0 | 3 |
| Execution buffer accesses | 8 | 4 |
| Reported index size | 30 MB | 39 MB |

```mermaid
flowchart TD
 A[Composite index] --> B[Heap for amount and visibility] --> C[Return rows]
 D[Covering index includes amount] --> E{Heap page all-visible?}
 E -->|Yes| F[Return index values]
 E -->|No| G[Check heap visibility] --> F
```
Zero heap fetches observed. INCLUDE stores payload, not search keys. Buffer accesses halved; rounded index size increased approximately 30%. Execution time increased approximately 24.1% in these individual runs. Different cache states and timing noise prevent causal conclusions. Shared reads do not prove physical disk I/O. Parent and child buffer counts overlap. Next repeat identical query without VACUUM, then demonstrate visibility map invalidation with an update and restoration by VACUUM if eligible. Write overhead of this covering index remains unmeasured.
