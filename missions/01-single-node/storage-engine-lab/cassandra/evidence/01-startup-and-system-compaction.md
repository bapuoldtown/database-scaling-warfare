# Cassandra startup and system compaction

PowerShell: `docker run -d --name warfare-cassandra -e MAX_HEAP_SIZE=1G -e HEAP_NEWSIZE=256M cassandra:5.0`
Image digest: sha256:2f273c245a9252da83fae68a926036c4ed7988c69a847c7b6e73e8f802eada31
Initial nodetool status returned: Error: No nodes present in the cluster. Has this node finished starting up?

Actual startup log excerpts (2026-12-05):
```text
13:46:42,102 Writing Memtable-local@440840882(94B serialized bytes, 4 ops, 690B (0%) on-heap, 0B (0%) off-heap), flushed range = [null, null)
13:46:42,102 Completed flushing /var/lib/cassandra/data/system/local-7ad54392bcdd35a684174e047860b377/nb-6-big-Data.db (57B) for commitlog position CommitLogPosition(segmentId=1796478347504, position=56211)
13:46:42,301 Node /172.17.0.3:7000 state jump to NORMAL
13:46:50,379 Starting listening for CQL clients on /0.0.0.0:9042 (unencrypted)...
13:46:50,382 Startup complete
13:46:50,514 Compacted (52763700-f0b2-11f1-ac66-c75e0652e9b9) 7 sstables to [/opt/cassandra/data/data/system/local-7ad54392bcdd35a684174e047860b377/nb-8-big,] to level=0. 862B to 668B (~77% of original) in 149ms. Read Throughput = 5.616KiB/s, Write Throughput = 4.352KiB/s, Row Throughput = ~2/s. 7 total partitions merged to 1. Partition merge counts were {7:1, }. Time spent writing keys = 53ms
```
Subsequent logs report deletion of all seven old SSTables (nb-1 through nb-7).

```mermaid
flowchart LR
 A[MemTable] --> B[Flush to SSTable]
 B --> C[Seven system SSTables]
 C --> D[Compaction]
 D --> E[One new SSTable]
 D --> F[Old SSTables deleted]
```

Evidence is from system.local, not application data. No throughput benchmark or durability test. Startup complete confirmed by logs; fresh nodetool status and CQL connection still pending. Next create RF1 lab keyspace and table, observe memtable, force flush and compaction. Single-node lab only; not a production security or availability configuration.
