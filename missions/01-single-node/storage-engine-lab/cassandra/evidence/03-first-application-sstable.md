# First application SSTable — actual evidence

## Objective
Observe physical SSTable components and distinguish in-memory mutations from flushed data.

## Commands and observed results
```powershell
docker exec warfare-cassandra find /var/lib/cassandra/data/database_warfare -type f
docker exec warfare-cassandra nodetool status
docker exec warfare-cassandra nodetool tablestats database_warfare.accounts
```

All eight files were observed under /var/lib/cassandra/data/database_warfare/accounts-a1508650f0b211f1ac66c75e0652e9b9/:

```
nb-1-big-Digest.crc32
nb-1-big-Statistics.db
nb-1-big-Index.db
nb-1-big-TOC.txt
nb-1-big-CompressionInfo.db
nb-1-big-Filter.db
nb-1-big-Data.db
nb-1-big-Summary.db
```

Node status: UN, datacenter1, 16 tokens, effective ownership 100%, load 119.2 KiB.

Selected actual table statistics:

| Metric | Observed |
|---|---:|
| Write Count | 1 |
| Write Latency | 0.17 ms |
| SSTable count | 1 |
| Old SSTable count | 0 |
| Max SSTable size | 4.962 KiB |
| Space used (live) | 5081 bytes |
| Number of partitions (estimate) | 1 |
| Memtable cell count | 0 |
| Memtable data size | 0 |
| Memtable switch count | 1 |
| Pending flushes | 0 |
| Bloom filter false positives | 0 |
| Bloom filter space used | 16 bytes |
| Local read count | 0 |

## Mental model
One logical SSTable consists of multiple physical components. Data.db holds data; Index.db helps locate partitions; Filter.db contains a Bloom filter; Summary.db samples the partition index; the other files hold metadata, compression information, integrity information and component inventory.

The previous account write has already been flushed, consistent with the one SSTable and empty active memtable. Exact flush trigger and timing were not observed. The account value was observed in the earlier lab, not decoded directly from Data.db here. Commit log listing and sync configuration were not supplied in this observation. Zero Bloom false positives with zero recorded local reads is not evidence of perfect filter accuracy. The single reported write latency is not a benchmark or proof of per-write durable sync.

## Next experiment
Disable automatic compaction temporarily for this lab table, write balance 8000 for account 1001, inspect memtable and SSTable count before manual flush. Restore automatic compaction after the controlled experiment.
