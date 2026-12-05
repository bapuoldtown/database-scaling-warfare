# Hash versus B-tree

Dataset: `CREATE TABLE hash_index_lab AS SELECT order_id, customer_id FROM lab_orders;` returned SELECT 1000000. ANALYZE succeeded.

```sql
CREATE INDEX idx_lab_btree ON hash_index_lab USING btree(customer_id);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM hash_index_lab WHERE customer_id = 50000;
SELECT pg_size_pretty(pg_relation_size('idx_lab_btree'));
DROP INDEX idx_lab_btree;
CREATE INDEX idx_lab_hash ON hash_index_lab USING hash(customer_id);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM hash_index_lab WHERE customer_id = 50000;
SELECT pg_size_pretty(pg_relation_size('idx_lab_hash'));
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM hash_index_lab WHERE customer_id BETWEEN 50000 AND 50100;
```

Actual B-tree plan:
```text
Bitmap Heap Scan on hash_index_lab (cost=4.50..43.34 rows=10 width=16) (actual time=1.134..2.005 rows=10 loops=1)
 Recheck Cond: (customer_id = 50000)
 Heap Blocks: exact=10
 Buffers: shared hit=4 read=9
 -> Bitmap Index Scan on idx_lab_btree (cost=0.00..4.50 rows=10 width=0) (actual time=1.071..1.071 rows=10 loops=1)
    Index Cond: (customer_id = 50000)
    Buffers: shared read=3
 Planning: Buffers: shared hit=21 read=1
 Planning Time: 0.229 ms
 Execution Time: 2.022 ms
```
Index size 9256 kB.

Actual Hash plan:
```text
Bitmap Heap Scan on hash_index_lab (cost=4.08..42.92 rows=10 width=16) (actual time=0.027..0.039 rows=10 loops=1)
 Recheck Cond: (customer_id = 50000)
 Heap Blocks: exact=10
 Buffers: shared hit=16
 -> Bitmap Index Scan on idx_lab_hash (cost=0.00..4.08 rows=10 width=0) (actual time=0.020..0.020 rows=10 loops=1)
    Index Cond: (customer_id = 50000)
    Buffers: shared hit=6
 Planning: Buffers: shared hit=16
 Planning Time: 0.181 ms
 Execution Time: 0.050 ms
```
Index size 32 MB.

Actual range plan:
```text
Gather (cost=1000.00..12792.20 rows=1022 width=16) (actual time=7.925..39.868 rows=1010 loops=1)
 Workers Planned: 2
 Workers Launched: 2
 Buffers: shared hit=1997 read=3443
 -> Parallel Seq Scan on hash_index_lab (cost=0.00..11690.00 rows=426 width=16) (actual time=5.276..30.378 rows=337 loops=3)
    Filter: ((customer_id >= 50000) AND (customer_id <= 50100))
    Rows Removed by Filter: 332997
    Buffers: shared hit=1997 read=3443
 Planning: Buffers: shared hit=4 read=3
 Planning Time: 1.121 ms
 Execution Time: 40.116 ms
```

## Interpretation
Observed 40.44x equality execution speedup is not a fair comparison: B-tree had 9 shared reads, Hash all hits. Shared reads may be served by OS cache. Total buffer accesses 13 vs 16; parent counts include children. Hash approximately 3.54x larger using rounded sizes. B-tree deduplication may contribute, not independently inspected. Hash supports equality only, not range or ordering or unique indexes in PostgreSQL. Range fell back to parallel sequential scan; per-loop row counts rounded. No B-tree range timing or repeated controlled benchmark, no write overhead comparison.

```mermaid
flowchart TD
 A[Query] --> B{Equality or range?}
 B -->|Equality| C[B-tree or Hash]
 B -->|Range| D[B-tree candidate]
 D --> E[Hash cannot support range]
 E --> F[Observed parallel sequential scan]
```

Staff takeaway: B-tree is the versatile default; choose Hash only for demonstrated equality workload benefit after measuring storage, latency and write tradeoffs. Index selection chapter practical scope complete; deeper visibility map experiment deferred. Next Cassandra LSM lab.
