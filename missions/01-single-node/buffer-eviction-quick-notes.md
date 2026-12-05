# Chapter 2 — Buffer eviction: backend interview essentials

## Five-point mental model
1. Shared buffers have finite capacity.
2. Frequently accessed pages tend to be retained through usage counts.
3. PostgreSQL uses clock-sweep to select eligible reusable buffers; pinned buffers cannot be evicted.
4. Dirty permanent data pages require safe writeback, including WAL-before-data ordering, before reuse. Writeback does not necessarily mean immediate physical synchronization of the data file.
5. Cache misses and dirty-buffer writeback can increase storage I/O and latency.

## Capacity example
Previously observed shared_buffers = 128 MiB and block_size = 8192 bytes imply 16384 buffer slots. Verify with SELECT count(*) FROM pg_buffercache; if the extension is installed. This count has not yet been experimentally supplied.

## Staff interview takeaway
Investigate cache misses, working-set size, storage latency and writeback pressure before blindly increasing memory. PostgreSQL shared-buffer misses may still hit the OS page cache.

## Scope
Conceptual coverage only. Detailed clock-sweep implementation and eviction benchmarks are optional specialist material, deferred to prioritize backend scaling and correctness. No new experiment claimed.
