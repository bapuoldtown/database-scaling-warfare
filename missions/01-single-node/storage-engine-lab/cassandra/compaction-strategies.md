# Cassandra compaction strategies

Compaction reduces overlapping versions and can reduce read and space amplification, but introduces additional writes. Strategy selection minimizes unnecessary rewriting rather than eliminating it.

## Simplified write amplification
Three equal-sized mutations flushed separately produce three record writes. Compacting all three versions into one adds one write: 4/3 = 1.33x. Compacting after each subsequent flush adds two writes: 5/3 = 1.67x. Excludes commit log, metadata and compression.

## Strategies
| Strategy | Principle | Tradeoff | Fit |
|---|---|---|---|
| STCS | Batch similarly sized SSTables | Generally lower write amplification, higher read/space amplification | Write-heavy |
| LCS | Non-overlapping key ranges within levels above L0 | Generally higher write amplification, lower read amplification | Read-heavy |
| TWCS | Group SSTables by time window | Avoid repeated merging of old immutable data; safely drop fully expired SSTables | Append-oriented TTL/time series |
| UCS | Configurable tiered and leveled behavior in Cassandra 5.0 | Tunable amplification balance | Mixed workloads |

These are qualitative comparisons, not benchmark results. TWCS is sensitive to late writes and mixed expiration times. Cassandra orders partitions by decorated keys, not numeric account IDs.

## Inspect actual table
```powershell
docker exec warfare-cassandra cqlsh -e "SELECT compaction FROM system_schema.tables WHERE keyspace_name = 'database_warfare' AND table_name = 'accounts';"
docker exec warfare-cassandra nodetool compactionstats
```

## Evidence
[Actual manual compaction](evidence/06-compaction-validation.md) reduced two SSTables to one, live space from 10161 to 5105 bytes, and preserved balance and mutation timestamp. This does not measure cumulative physical write amplification or compare strategies.

## Proposed controlled comparison
Use separate tables with identical schemas, data, flush schedule and workload; configure different strategies, allow background compaction to settle, measure bytes flushed and compacted, SSTables per read, latency, live space and backlog. Repeat runs. Do not force major compaction to compare automatic strategy behavior. TWCS requires a suitable time-series workload. Current strategy inspection and comparison remain pending.

Monitor disk headroom, compaction backlog, read/write latency and ingestion rate. Throttling protects foreground traffic but can accumulate backlog. Restore automatic compaction on the original lab table if not already restored.
