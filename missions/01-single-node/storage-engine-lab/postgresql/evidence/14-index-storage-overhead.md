# Experiment 002.6 — Index storage overhead

## Actual learner output
```sql
SELECT relname, pg_size_pretty(pg_relation_size(relid)) AS heap_size,
       pg_size_pretty(pg_indexes_size(relid)) AS indexes_size
FROM pg_stat_user_tables
WHERE relname IN ('write_lab_a', 'write_lab_b') ORDER BY relname;
```
```text
   relname   | heap_size | indexes_size
-------------+-----------+--------------
 write_lab_a | 5096 kB   | 2208 kB
 write_lab_b | 5096 kB   | 3328 kB
(2 rows)
```

## Consolidated evidence
Identical reported heap sizes; additional aggregate index storage 1120 kB (approximately 50.7% increase). Earlier insert experiment measured 48.3% higher statement execution time and 50.7% more WAL bytes. These are single-run observations, not universal costs. Individual index sizes were not measured, and heap main-fork plus indexes is not total database storage.

## Next experiment — B-tree vs BRIN
Use existing lab_orders.created_at, generated in descending timestamp order. Inspect physical correlation using pg_stats before creating competing indexes. Compare identical timestamp range queries and index sizes, with only one candidate timestamp index available at a time. No BRIN results yet.
