# PostgreSQL writes — from one record to a sudden burst

**Goal:** Explain how one database node handles writes efficiently without sacrificing normal synchronous commit durability.

![PostgreSQL write lifecycle](assets/postgres-write-flow.svg)

## 1. Seven puzzle pieces

| Piece | Simple meaning |
|---|---|
| Heap | Actual table row versions |
| Index | Search structure pointing to row locations |
| Page | Unit of storage, normally 8 KiB |
| Shared buffers | Working copies of heap and index pages in RAM |
| Dirty page | Modified buffer needing writeback |
| WAL buffers | Temporary memory for binary recovery records |
| WAL files | Persistent recovery journal in pg_wal |

Dirty does not mean corrupted or uncommitted. A committed transaction can still have dirty heap pages. A clean buffer does not by itself prove that the corresponding file bytes are durable: OS caching and synchronization matter.

## 2. Follow one write

```sql
BEGIN;
UPDATE accounts SET balance = 9500 WHERE account_id = 1001;
COMMIT;
```

1. Locate the row using a suitable access path.
2. Modify the heap page in shared buffers, creating a new MVCC row version. Maintain indexes if needed; HOT can sometimes avoid index maintenance.
3. Generate WAL describing changes. The modified buffers are dirty.
4. At commit, generate a commit record and ensure the required WAL is durable (normal synchronous_commit=on, fsync=on, local durability).
5. Return successful commit acknowledgment. Heap pages need not yet be persisted.
6. Write modified pages back separately; checkpoints ensure required data is persisted and establish a recovery starting point.

Steps 2 and 3 are a conceptual grouping, not a claim about exact internal instruction order. Required WAL must be flushed before corresponding dirty data pages are written out.

## 3. Why a single node handles bursts efficiently

### Combine modifications in RAM

Five inserts into the same cached page may require only one later page writeback, rather than five. This is an illustrative possibility, not a guarantee.

### Share durability costs: group commit

Imagine three independent transactions whose commit records end at simplified WAL positions 100, 200 and 300.

| Durable WAL position | Clients eligible for local commit ACK |
|---|---|
| 100 | A |
| 200 | A, B |
| 300 | A, B, C |

If one flush covers all three, all three can be acknowledged. No transactions are merged, and no recovery records are skipped. If a flush hypothetically costs 2 ms, three serialized flushes cost 6 ms versus 2 ms for one shared flush; these are teaching numbers, not benchmark results. PostgreSQL does not wait for a fixed group size.

### Pace data-page writeback

The background writer helps maintain reusable clean buffers; the checkpointer writes required dirty pages and synchronizes data files. Backends can also write pages under pressure. This separates much data-page I/O from commit latency.

## 4. WAL sync versus checkpoint

| | WAL sync | Checkpoint |
|---|---|---|
| What | Make required WAL durable | Persist required modified data and establish recovery redo point |
| When | Synchronous commit if required WAL is not already durable; also other WAL flush paths | Time, WAL volume, manual request, shutdown |
| Destination | pg_wal files | Heap/index and other required data files, plus checkpoint WAL/control metadata |
| Commit waits? | Normally yes for required local WAL | No, not normally |

Actual lab settings: synchronous_commit=on, fsync=on, full_page_writes=on; checkpoint_timeout=5min, max_wal_size=1GB, checkpoint_completion_target=0.9. max_wal_size is a soft limit and drives WAL-volume checkpoint scheduling; completion target controls pacing. WAL buffers are reusable RAM, not the accumulated WAL files. A checkpoint does not empty shared buffers or necessarily make every buffer clean under concurrent writes.

## 5. Actual evidence from our labs

- [Physical heap and index files](storage-engine-lab/postgresql/evidence/04-physical-heap-index-files.md): heap 8 KiB, index 16 KiB.
- [Dirty page and flushed WAL](evidence/04-dirty-page-flushed-wal.md): buffer 2080, block 0, isdirty=true; insert/write/flush LSN all 0/302F988. Cluster-wide snapshot, not proof of individual record contents.
- [Clean buffer observation](evidence/05-checkpoint-clean-buffer.md): same buffer later clean; background writeback could also explain it.
- [Checkpoint settings](evidence/06-checkpoint-configuration.md).
- [Crash recovery logs](evidence/10-automatic-crash-recovery.md): automatic recovery started redo at 0/15445B0, matching earlier checkpoint redo position.
- [Recovered account](evidence/11-post-crash-balance-verification.md): balance 800 after process crash and restart. This does not prove power-loss durability or that this exact page required replay.
- [Index write overhead](storage-engine-lab/postgresql/evidence/13-index-write-overhead-results.md): 100,000 inserts with primary key only took 268.614 ms and generated 14,107,620 WAL bytes; with an extra index, 398.328 ms and 21,265,556 WAL bytes. Observed statement time +48.3%, WAL +50.7%. Single runs, not controlled throughput or commit-latency benchmarks.

Group commit and burst behavior are explained conceptually here; a controlled concurrent workload experiment remains pending.

## 6. When the burst exceeds capacity

A hypothetical node processes 8,000 writes/sec while 10,000 arrive/sec. A three-second burst creates 6,000 pending requests if the queue can hold them and none are rejected. Sustained overload cannot be solved by RAM alone.

Diagnose before scaling: WAL sync latency, CPU, lock waits, storage latency, dirty-page pressure, checkpoint activity, connection saturation and index overhead. Use bounded connection pools, backpressure, suitable batching, index optimization and storage improvements. Shard when independent writes must exceed a single primary's sustainable capacity. Read replicas do not increase primary write capacity.

## 7. Interview checkpoints

- Can a committed page be dirty? Yes; required WAL can already be durable.
- Does group commit merge transactions? No; it shares flush costs.
- Can a flush to position 200 acknowledge a commit ending at 300? No.
- Does a checkpoint trigger every commit? No.
- Does a dirty page mean data loss? No; durable WAL enables recovery.
- Why do indexes cost writes? They can add page modifications and WAL.
- Does a queue solve sustained overload? No; it only absorbs finite bursts.
- Can PostgreSQL write a dirty page before its required WAL is durable? No.

**Remember: combine in RAM, share WAL flushes, pace page writeback.**

Next: Cassandra LSM storage — commit log, memtable, immutable SSTables and compaction.
