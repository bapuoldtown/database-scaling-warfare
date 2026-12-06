# Actual compaction configuration

Table database_warfare.accounts reports SizeTieredCompactionStrategy, min_threshold=4, max_threshold=32.

```text
concurrent compactors            2
pending tasks                    0
compactions completed            2
data compacted                   1187
compressed data compacted        1122
compactions aborted              0
compactions reduced              0
sstables dropped from compaction 0
15 minute rate                   0.03/minute
mean rate                        2.78/hour
compaction throughput (MiB/s)    64.0
```

STCS normally selects similarly sized SSTables in eligible buckets with minimum four and maximum 32 inputs. Manual major compaction is not governed by the normal selection threshold. Metrics are node-wide; no per-table write amplification or comparative strategy performance is established. Automatic compaction restoration is not confirmed. Next use separate STCS and LCS tables for a controlled comparison.