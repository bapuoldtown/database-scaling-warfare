# GIN validation

```sql
CREATE INDEX idx_products_attributes ON products USING GIN(attributes);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM products WHERE attributes @> '{"brand":"brand_42"}';
SELECT pg_size_pretty(pg_relation_size('idx_products_attributes'));
```
Actual output:
```text
 Bitmap Heap Scan on products  (cost=26.82..1407.18 rows=1010 width=83) (actual time=0.810..1.754 rows=1000 loops=1)
   Recheck Cond: (attributes @> '{"brand": "brand_42"}'::jsonb)
   Heap Blocks: exact=1000
   Buffers: shared hit=1033
   ->  Bitmap Index Scan on idx_products_attributes  (cost=0.00..26.57 rows=1010 width=0) (actual time=0.675..0.676 rows=1000 loops=1)
         Index Cond: (attributes @> '{"brand": "brand_42"}'::jsonb)
         Buffers: shared hit=33
 Planning:
   Buffers: shared hit=22
 Planning Time: 4.434 ms
 Execution Time: 1.833 ms
```
Index size: 1960 kB.

Baseline 61.426 ms, 1429 shared hits, 99000 rejected rows. GIN 1.833 ms, 1033 shared hits, 1000 returned rows. Observed execution speedup 33.51x, buffer reduction 27.71%. Both runs all shared hits. Planning time increased from 0.312 to 4.434 ms. Parent buffer counts include child counts. Single runs, no controlled benchmark or CPU profiling. GIN write overhead not measured.

```mermaid
flowchart TD
 A[JSONB containment query] --> B[GIN bitmap index scan] --> C[Bitmap heap scan and recheck] --> D[1000 rows]
```
## Index selection cheat sheet
| Access pattern | Candidate |
|---|---|
| Scalar equality/range | B-tree |
| Filter and order | Composite B-tree |
| Narrow projection | Covering B-tree, visibility permitting |
| Physically correlated large table | BRIN |
| JSONB containment, arrays, full-text | GIN with appropriate operator class |
| Equality only | Hash, evaluate against B-tree |
| Spatial/range operators | GiST with appropriate operator class |
| Specialized partitioned search | SP-GiST |

Visibility map mutation experiment deferred at learner request. Next: Cassandra LSM storage engine lab. No Cassandra results yet.
