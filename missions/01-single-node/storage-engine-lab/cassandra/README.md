# Cassandra LSM storage — Staff engineering quick revision

## Mental map
```mermaid
flowchart TD
 W[Client write] --> C[Commit log: recovery]
 W --> M[MemTable: mutations]
 M -->|Flush| S[Immutable SSTables]
 S --> K[Compaction: merge and reconcile]
 K --> N[New SSTable; retire old inputs safely]
 R[Client read] --> M
 R --> B[Bloom filters: candidate SSTables]
 B --> I[Partition index and data lookup]
 I --> V[Reconcile mutation timestamps]
 M --> V
```
Conceptual diagram, not exact execution ordering. Commit-log sync and acknowledgement depend on configuration. SSTables organize partitions by decorated key/token and clustering rows by clustering order, not necessarily numeric partition key order.

## Actual evidence
- [Startup and system compaction](evidence/01-startup-and-system-compaction.md)
- [Keyspace and first write](evidence/02-keyspace-and-first-write.md)
- [First application SSTable](evidence/03-first-application-sstable.md)
- [MemTable mutation](evidence/04-memtable-mutation.md)
- [Manual flush](evidence/05-manual-flush-two-sstables.md)
- [Compaction](evidence/06-compaction-validation.md)

| Metric | Before flush | After flush | After compaction |
|---|---:|---:|---:|
| SSTables | 1 | 2 | 1 |
| MemTable bytes | 57 | 0 | 0 |
| Live SSTable bytes | 5081 | 10161 | 5105 |
| Write count | 2 | 2 | 2 |

Compaction reduced live space by 49.76% in this tiny experiment. Balance 8000 and timestamp 1796517569736593 were unchanged across compaction. Physical generations nb-1 and nb-2 were replaced by nb-3. Individual input files were not decoded.

## Bloom filters
A correctly functioning filter says definitely absent or possibly present. False positives are possible, false negatives are not. It cannot identify the newest mutation. If a key exists in 100 SSTables, all 100 filters can correctly report possible presence. Compaction reduces overlapping versions; other read-path optimizations also apply. Learner correctly answered all three flush, compaction and Bloom filter checkpoints. Bloom filter behavior was conceptual here, not a measured false-positive experiment.

## Staff interview tradeoffs
- Read amplification: multiple candidate SSTables per logical read.
- Write amplification: background compaction rewrites data.
- Space amplification: overlapping versions and temporary compaction output.
- Monitor compaction backlog, disk headroom, read/write tail latency and SSTables per read.
- Choose compaction strategy based on workload; do not routinely force major compaction.
- PostgreSQL uses heap pages, indexes, WAL and dirty-page writeback; Cassandra uses commit log, MemTables and immutable SSTables. Both have finite resources. No comparative throughput benchmark was performed.
- Cassandra RF=1 single-node lab does not validate distributed availability, quorum, repair or consistency.
- Commit-log sync configuration and crash durability were not tested here.

## Cleanup
```powershell
docker exec warfare-cassandra nodetool enableautocompaction database_warfare accounts
```
Restoration not yet confirmed. Next chapter: PostgreSQL MVCC, isolation and concurrency.
