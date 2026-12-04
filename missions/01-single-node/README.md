# Mission 01 — Single-node database internals

**Status:** In progress. The UPDATE, dirty-page, WAL-flush and checkpoint experiments have **not yet been observed**.

## Engineering questions

- What is held in shared buffers compared with WAL buffers?
- When does an UPDATE dirty a table page?
- When are WAL bytes inserted, written, and durably flushed?
- Why can COMMIT complete before data pages are written?
- What does a checkpoint guarantee?
- What changes under asynchronous commit or different durability settings?

## Environment — reported observations from earlier local session

| Setting | Observed |
| --- | --- |
| Docker container | `mbr-pg-durable` |
| PostgreSQL | 17.11 |
| Host/container ports | 5544 / 5432 |
| `shared_buffers` | 128MB |
| `wal_buffers` | 4MB |
| `effective_cache_size` | 4GB (planner estimate, not reserved memory) |
| `work_mem` | 4MB |
| `block_size` | 8192 bytes |
| `max_connections` | 100 |
| `data_directory` | `/var/lib/postgresql/data` |

These are prior user-provided terminal observations, not new measurements performed by this repository.

## Current experiment

See [Lab 01: UPDATE → WAL → checkpoint](experiments/01-buffer-wal-checkpoint.md).

## Terminology

**Shared buffers:** PostgreSQL's memory cache of relation/index pages. Page changes generally dirty shared buffers.

**WAL buffers:** In-memory staging for write-ahead log records. They are **not** modified copies of table data pages.

**WAL write vs flush:** Writing WAL to the operating system's page cache is different from requesting durability by flushing it to stable storage. Postgres functions expose positions, but not raw WAL-buffer contents.

**Checkpoint:** Establishes a recovery point and ensures necessary modified data pages and related WAL are persisted. Background writes can occur independently of manual checkpoints.

## Evidence rules

- Use synthetic data.
- Copy real outputs into `evidence/` only after the experiment.
- Mark uncertainties and non-deterministic observations explicitly.
- Avoid relying on cumulative cluster counters as proof of a single operation without before/after deltas.
- Do not infer that the physical storage device has persisted data solely because a path is visible inside Docker.
