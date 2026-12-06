# Manual flush — two SSTables validated

## Commands
```powershell
docker exec warfare-cassandra nodetool tablestats database_warfare.accounts
docker exec warfare-cassandra nodetool flush database_warfare accounts
docker exec warfare-cassandra nodetool tablestats database_warfare.accounts
docker exec warfare-cassandra find /var/lib/cassandra/data/database_warfare -type f
```

## Actual evidence

| Metric | Before | After |
|---|---:|---:|
| Write Count | 2 | 2 |
| SSTable count | 1 | 2 |
| Old SSTable count | 0 | 0 |
| Space used (live), bytes | 5081 | 10161 |
| Memtable cell count | 1 | 0 |
| Memtable data size | 57 | 0 |
| Memtable switch count | 1 | 2 |
| Pending flushes | 0 | 0 |
| Bloom filter space used | 16 | 32 |
| Off heap memory used (total) | 36 | 72 |
| Number of partitions (estimate) | 2 | 1 |

Physical directory: /var/lib/cassandra/data/database_warfare/accounts-a1508650f0b211f1ac66c75e0652e9b9/

Both nb-1-big and nb-2-big were observed, each with Data.db, Index.db, Filter.db, Summary.db, Statistics.db, CompressionInfo.db, Digest.crc32 and TOC.txt (16 files total).

## Mental model

Before: active MemTable contains new mutation, existing SSTable remains.
After: active MemTable empty, two immutable SSTable generations present.

Expected values from lab instructions: old balance 10000 in generation 1, newer balance 8000 in generation 2. Individual file contents and timestamps have not yet been decoded. No checksum comparison was performed. The partition count is an estimate, not an exact count of unique keys. The live-space increase is not a general write-amplification benchmark. No commit-log sync timing was measured.

Flush creates new SSTables; compaction merges selected SSTables. Next verify the logical read and then inspect compaction. Restore automatic compaction at experiment end.
