# Strategy 6 — HOT updates and fillfactor

## Observed baseline
Three tables with driver_id BIGINT PRIMARY KEY, latitude and longitude DOUBLE PRECISION; A and C configured with fillfactor 70, B with 100. User supplied successful INSERT 0 10000 for each table.

```sql
SELECT relname AS table_name, pg_size_pretty(pg_relation_size(relid)) AS heap_size, pg_size_pretty(pg_indexes_size(relid)) AS index_size FROM pg_stat_user_tables WHERE relname IN ('hot_test_a','hot_test_b','hot_test_c') ORDER BY relname;
```

```text
 table_name | heap_size | index_size
------------+-----------+------------
 hot_test_a | 736 kB    | 240 kB
 hot_test_b | 512 kB    | 240 kB
 hot_test_c | 736 kB    | 240 kB
(3 rows)
```

Fillfactor 70 uses 224 kB more heap space (+43.75%) for this dataset. Assuming 8 KiB blocks, 92 versus 64 heap pages. Index sizes equal. These are observed relation sizes, not physical write counts.

## Next experiment (pending)
A: change indexed driver_id to driver_id + 10000; B and C: change latitude and longitude. Capture EXPLAIN (ANALYZE, BUFFERS, WAL), HOT counters and post-update sizes. A versus C changes the update semantics and may have different index locality; B versus C isolates fillfactor more directly. No HOT ratio, WAL savings or throughput has been measured yet. Fillfactor 100 does not disable HOT; 70 does not guarantee HOT.
