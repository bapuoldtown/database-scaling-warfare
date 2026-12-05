# GIN baseline and EXPLAIN reading guide

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM products WHERE attributes @> '{"brand":"brand_42"}';
```
Actual learner output:
```text
 Seq Scan on products  (cost=0.00..2679.00 rows=1010 width=83) (actual time=0.035..61.213 rows=1000 loops=1)
   Filter: (attributes @> '{"brand": "brand_42"}'::jsonb)
   Rows Removed by Filter: 99000
   Buffers: shared hit=1429
 Planning:
   Buffers: shared hit=9
 Planning Time: 0.312 ms
 Execution Time: 61.426 ms
```
## Reading the plan
- Cost is an optimizer unit, not milliseconds. Startup and total cost estimate work before first row and to completion.
- Estimated rows 1010 versus actual 1000; width 83 estimated bytes per output row.
- Actual startup and total node times are milliseconds; actual rows and times are per-loop averages when loops exceed one.
- 99000 rejected plus 1000 returned: 100000 visible rows evaluated, 1% matched.
- 1429 shared hits, about 11.16 MiB of page accesses at 8 KiB per page, not unique memory or physical disk I/O.
- Planning 0.312 ms; execution 61.426 ms. Execution is not end-to-end API latency.
- Shared read means loading into shared buffers, potentially from OS cache; dirtied means clean to dirty; written means backend wrote buffers, not necessarily durable flush.
- Read plans from child nodes toward parents; compare estimates, actual rows, loops, filters, sorts and buffers. Parent buffer counts include child counts.
- EXPLAIN ANALYZE actually executes the statement, including modifications.

```mermaid
flowchart TD
 A[100000 rows] --> B[Sequential scan and JSONB filter]
 B --> C[1000 matching rows]
 B --> D[99000 rejected rows]
```
## Next
```sql
CREATE INDEX idx_products_attributes ON products USING GIN(attributes);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM products WHERE attributes @> '{"brand":"brand_42"}';
SELECT pg_size_pretty(pg_relation_size('idx_products_attributes'));
```
GIN improvement remains unmeasured. Baseline is one execution; timing alone cannot establish CPU bottleneck or sustained throughput.
