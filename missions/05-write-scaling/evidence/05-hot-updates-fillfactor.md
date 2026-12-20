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

## Observed update results (partial)

| Run | Execution ms | psql elapsed ms | WAL records | WAL bytes | FPI | Shared hits | Dirtied | Written |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A indexed key +10000 | 239.126 | 277.360 | 25611 | 2356863 | 95 | 45907 | 78 | 78 |
| B GPS first | 302.596 | 345.363 | 30135 | 3016968 | 94 | 60428 | 91 | 91 |
| B GPS second (accidental repeat) | 370.036 | 412.115 | 29809 | 2167500 | 0 | 59974 | 0 | 0 |

After pg_stat_force_next_flush and pg_stat_clear_snapshot, A total 10000 HOT 0 non-HOT 10000 (0.00%); B total 20000 HOT 109 non-HOT 19891 (0.55%); C total 0 HOT 0 non-HOT 0 (undefined percentage). C was not updated; B was accidentally updated twice. B HOT counters are cumulative and cannot establish the first-run HOT ratio. A changes indexed values, B changes non-indexed values; different index locality and FPI counts confound timing and WAL comparisons. EXPLAIN WAL is statement-level, not commit WAL or physical disk writes. Next run C once and capture stats; a fresh B-equivalent table is needed for clean first-run HOT ratio comparison. No final performance conclusion yet.

## Final observed C update

```sql
EXPLAIN (ANALYZE, BUFFERS, WAL) UPDATE hot_test_c SET latitude=12.98, longitude=77.60;
```
Execution 256.595 ms; psql elapsed 364.841 ms; WAL records 21276, FPI 122, bytes 2414536; shared hits 42767, dirtied 203, written 78; scan 10000 rows, 92 shared hits. After stats flush and snapshot clear:

| Table | Updates | HOT | Non-HOT | HOT % |
|---|---:|---:|---:|---:|
| A | 10000 | 0 | 10000 | 0.00 |
| B | 20000 | 109 | 19891 | 0.55 |
| C | 10000 | 4416 | 5584 | 44.16 |

C avoided 4416 new B-tree index entries (one PK index). Compared with B first GPS update, C execution time was 15.20% lower, statement WAL bytes 19.97% lower, WAL records 29.40% lower. However psql elapsed was 364.841 vs 345.363 ms (5.64% higher). Initial heap storage +43.75%. FPI differed (122 vs 94), and C ran after B twice. Single sequential runs, no controlled checkpoint/cache state, no p99 or sustained throughput, no physical I/O proof. B HOT ratio cumulative across two updates. Post-update relation sizes and direct ctid inspection remain pending. Do not claim guaranteed performance improvement.

## Mental model and interview conclusion
MVCC creates new tuple versions. HOT can reuse the existing B-tree entry if indexed values are unchanged and the new tuple fits on the same heap page; ctid block number stays the same, tuple slot changes (illustrative, not observed here). Table fillfactor reserves insertion space, not a guaranteed HOT percentage. Rough equal-size full-table update estimate 30/70=42.86%, close to observed 44.16%; actual space and pruning vary. HOT still generates heap WAL and requires durability. Lower fillfactor trades storage/cache density for opportunities to reduce index maintenance. Monitor delta n_tup_hot_upd/n_tup_upd, WAL, bloat, vacuum and latency; tune for workload. Indexed GPS fields would prevent ordinary B-tree HOT when changed. PostgreSQL summarizing indexes such as BRIN have special handling. Core mechanism demonstrated; controlled benchmark and post-update size comparison remain optional follow-ups.

Dedicated to Baba Khatushyam and accessible engineering education.
