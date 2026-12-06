# STCS vs LCS final validation

## Actual node-wide compactionstats
```text
concurrent compactors            2
pending tasks                    0
compactions completed            17
data compacted                   64981308
compressed data compacted        56106192
compactions aborted              0
compactions reduced              0
sstables dropped from compaction 0
15 minute rate                   0.38/minute
mean rate                        14.69/hour
compaction throughput (MiB/s)    64.0
```
Previous node-wide completed count 2, delta 15; cannot attribute all compactions or bytes to either table.

## Actual tablestats
| Metric | STCS | LCS |
|---|---:|---:|
| Local write count | 100000 | 100000 |
| SSTable count | 1 | 1 |
| Old SSTable count | 0 | 0 |
| Max SSTable KiB | 245.975 | 239.598 |
| Live and total bytes | 251878 | 245348 |
| Initial live bytes | 251685 | 245437 |
| Off heap bytes | 14452 | 8124 |
| Compression ratio | 0.22407 | 0.22356 |
| Estimated partitions | 10135 | 10135 |
| Memtable switches | 10 | 10 |
| Memtable cells/data/offheap | 0 | 0 |
| Pending flushes | 0 | 0 |
| Local read count before verification | 0 | 0 |
| Local write latency | NaN | NaN |
| Bloom filter bytes | 12680 | 6352 |
| Bloom filter offheap bytes | 12672 | 6344 |
| Index summary offheap bytes | 1580 | 1580 |
| Compression metadata offheap bytes | 200 | 200 |
| Unrepaired KiB | 380.859 | 380.859 |

LCS levels [1,0,0,0,0,0,0,0,0]; level bytes [87188,0,0,0,0,0,0,0,0]. Keyspace write count 200002, including two original accounts writes. No reported pending compactions.

## Actual correctness verification
```sql
SELECT * FROM database_warfare.accounts_stcs WHERE account_id = 1001;
SELECT * FROM database_warfare.accounts_lcs WHERE account_id = 1001;
```
Both returned account_id 1001, balance 100000.

## Interpretation and limitations
Tenfold mutation count with nearly unchanged live storage is consistent with obsolete-version consolidation. Both strategies ended with one SSTable. LCS remained in L0, so higher-level non-overlap was not demonstrated. Small dataset and 1 MiB target did not yield the intended higher-level observation. No per-table cumulative write bytes, controlled latency measurements, full-dataset correctness check, or measured write amplification. Node-wide compacted bytes include unrelated activity. Bloom filter settings not verified. NaN latency is not zero. Single-node lab only. Original accounts automatic compaction restoration not confirmed.

## Reproduction
Create identical account tables with STCS and LCS (1 MiB target); for rounds 1 through 10 generate CSV of account IDs 1 through 10000 with balance round*10000, COPY into both tables and flush each table each round. Allow automatic compaction to settle. Collect nodetool compactionstats, tablestats and point reads. No forced major compaction in comparison procedure.

[Setup](08-strategy-comparison-setup.md) | [Baseline](09-strategy-first-ingestion.md) | [Strategy theory](../compaction-strategies.md)

Core Cassandra storage-engine learning complete; deeper comparative strategy benchmark deferred, not marked validated.