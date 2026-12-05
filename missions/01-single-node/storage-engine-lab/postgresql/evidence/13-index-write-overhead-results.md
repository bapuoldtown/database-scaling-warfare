# Experiment 002.6 — Index write overhead results

## Actual commands and output
```sql
EXPLAIN (ANALYZE, BUFFERS, WAL)
INSERT INTO write_lab_a SELECT i, (i % 10000) + 1, 500 FROM generate_series(1, 100000) AS i;
```
```text
 Insert on write_lab_a  (cost=0.00..2000.00 rows=0 width=0) (actual time=268.375..268.376 rows=0 loops=1)
   Buffers: shared hit=301138 read=1 dirtied=913 written=915, temp read=171 written=171
   WAL: records=200274 bytes=14107620
   ->  Function Scan on generate_series i  (cost=0.00..2000.00 rows=100000 width=20) (actual time=26.848..41.866 rows=100000 loops=1)
         Buffers: temp read=171 written=171
 Planning Time: 0.134 ms
 Execution Time: 268.614 ms
```
```sql
EXPLAIN (ANALYZE, BUFFERS, WAL)
INSERT INTO write_lab_b SELECT i, (i % 10000) + 1, 500 FROM generate_series(1, 100000) AS i;
```
```text
 Insert on write_lab_b  (cost=0.00..2000.00 rows=0 width=0) (actual time=398.028..398.028 rows=0 loops=1)
   Buffers: shared hit=501004 read=2 dirtied=1056 written=1054, temp read=171 written=171
   WAL: records=301985 bytes=21265556
   ->  Function Scan on generate_series i  (cost=0.00..2000.00 rows=100000 width=20) (actual time=7.225..25.022 rows=100000 loops=1)
         Buffers: temp read=171 written=171
 Planning Time: 0.056 ms
 Execution Time: 398.328 ms
```

## Interpretation
Additional secondary index: 48.3% higher statement execution time, 50.7% more WAL bytes, 66.4% more shared hits, 15.7% more buffers dirtied. Additional WAL bytes = 7,157,936. Both function scans report temporary block activity; parent and child counters overlap. INSERT without RETURNING reports zero output rows at the top node, not zero inserted rows. Verify counts separately. Buffer hits are accesses, not unique pages. WAL generation is not physical disk write amplification or flush latency. Single runs, differing cache/checkpoint states and execution order prevent a controlled causal latency estimate; statement time excludes full commit latency. Index maintenance is a read/write tradeoff.

## Next step
```sql
SELECT relname, pg_size_pretty(pg_relation_size(relid)) AS heap_size,
       pg_size_pretty(pg_indexes_size(relid)) AS indexes_size
FROM pg_stat_user_tables WHERE relname IN ('write_lab_a', 'write_lab_b') ORDER BY relname;
```
Index storage measurements pending. Then compare B-tree and BRIN on physically correlated timestamps.
