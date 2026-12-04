# Mental model — How a database write works

## Objective
Understand how PostgreSQL makes writes fast and durable.

## Six steps
1. Locate the data page in shared buffers or load it from storage.
2. Modify the page (new MVCC tuple version) and mark it dirty.
3. Generate WAL records describing changes.
4. Flush required WAL at normal synchronous commit.
5. Acknowledge success to the client.
6. Persist modified data pages later, respecting WAL-before-data ordering.

```mermaid
flowchart TD
    A[UPDATE] --> B[Shared buffers: dirty page]
    A --> C[WAL buffers: change records]
    C --> D[Durable WAL at commit]
    D --> E[Commit success]
    B -. Later writeback .-> F[Data file]
```

## Actual lab evidence
- Buffer 2080, block 0, isdirty = true.
- Insert, write and flush LSN all equal 0/302F988.
- UPDATE 1 reported success.

This illustrates the separation of WAL flush and data-page writeback. The settings and exact commit record still require verification; the diagram assumes normal synchronous commit and fsync enabled. Background writes may occur earlier than depicted.

## Why this design?
- Performance: avoid synchronously persisting every modified data page.
- Durability: WAL supports crash recovery.
- Throughput: consolidate page modifications into fewer data-file writes.

**Remember: shared buffers for performance, WAL for durability.**

For detailed commands and limitations, see [actual evidence](evidence/04-dirty-page-flushed-wal.md).

## Next experiment
Verify durability settings, run CHECKPOINT, and observe the dirty flag again.
