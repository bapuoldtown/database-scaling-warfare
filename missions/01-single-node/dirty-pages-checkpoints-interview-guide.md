# Dirty pages, WAL and checkpoints — zero to Staff

## Objective
Understand how a PostgreSQL write is fast and durable, before studying write scaling.

## Foundation
| Concept | Meaning |
|---|---|
| Data page | Block containing database data |
| Shared buffers | Data pages cached in RAM |
| Clean page | No pending page modifications to write back |
| Dirty page | Modified in RAM and requires writeback; not necessarily uncommitted or corrupt |
| WAL buffers | Temporary RAM for change records |
| WAL files | Persistent recovery records |
| Checkpoint | Ensures required dirty pages are written and synced and establishes a recovery redo point |

```mermaid
flowchart TD
 A[UPDATE] --> B[Shared buffers: dirty page]
 A --> C[WAL buffers: change records]
 B -->|Checkpoint or other writeback| D[Data files]
 C -->|WAL flush| E[pg_wal files]
 E -->|Normal durable commit| F[Client success]
```

WAL-before-data ordering requires relevant WAL to be flushed before a dirty permanent data page is written. Checkpoints also record checkpoint information in WAL. A clean buffer alone does not prove physical durability: OS caching and sync matter. Checkpoints do not empty shared buffers.

## Actual lab evidence
- PostgreSQL 17.11; shared_buffers 128 MB, wal_buffers 4 MB, block size 8192 bytes.
- Account balance updated from 10000 to 9500; UPDATE 1.
- Buffer 2080, heap block 0: dirty flag t, later f.
- WAL insert/write/flush positions all 0/302F988 at observation.
- checkpoint_timeout 5min, max_wal_size 1GB (soft target), checkpoint_completion_target 0.9.
- The actual CHECKPOINT command output and durability settings were not supplied; background writeback could explain the clean flag. Physical file bytes and crash recovery remain unverified.

See [dirty buffer evidence](evidence/04-dirty-page-flushed-wal.md), [clean buffer evidence](evidence/05-checkpoint-clean-buffer.md), and [configuration](evidence/06-checkpoint-configuration.md).

## Staff interview revision
| Question | Short answer / tradeoff |
|---|---|
| Must a data page be persisted before commit? | No. Normal synchronous commit waits for required WAL durability, not data-page persistence. |
| Can a dirty page contain committed data? | Yes. Dirty describes writeback status, not transaction visibility. |
| Why WAL before data? | Recovery information must be durable before the corresponding permanent page write. |
| Does checkpoint clear RAM? | No. Clean cached pages may remain resident. |
| Why checkpoints? | Reduce crash recovery work and allow eligible old WAL to be recycled. |
| Why early checkpoints? | Heavy WAL generation can trigger them before the time interval. max_wal_size is not a hard cap. |
| Why avoid excessively frequent checkpoints? | More writeback and potentially more full-page images; longer intervals can increase recovery work. |
| What is group commit? | Multiple commits can share a WAL flush, improving throughput. |
| What does asynchronous commit trade away? | Recent acknowledged transactions may be lost in a crash, though database consistency is preserved. |
| Why full-page images? | With full_page_writes enabled, first modification after checkpoint normally logs a page image to help recover torn pages. |
| Why can updates be expensive? | MVCC versions, index maintenance, WAL, page writes and vacuum create work; HOT can avoid new index entries when eligible. |

## Advanced learning sequence (pending experiments)
1. Verify fsync and synchronous_commit; demonstrate controlled crash recovery in an isolated lab.
2. Observe WAL records and page versions; explain MVCC and HOT.
3. Study buffer replacement and storage I/O.
4. Benchmark group commit/batching, WAL pressure, checkpoint frequency and write amplification.
5. Observe dead tuples and autovacuum; diagnose production tradeoffs.

Keep the foundation short; separate measured evidence from expected behavior. Do not disable durability on production systems for performance.
