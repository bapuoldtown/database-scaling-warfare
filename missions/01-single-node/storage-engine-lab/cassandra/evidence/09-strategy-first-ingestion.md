# First ingestion baseline

Both tables imported identical 10,000 accounts using cqlsh COPY, zero skipped, then nodetool flush database_warfare accounts_stcs accounts_lcs.

| Metric | STCS | LCS |
|---|---:|---:|
| Import duration seconds | 3.608 | 1.983 |
| Local write count | 10000 | 10000 |
| SSTable count | 1 | 1 |
| Live bytes | 251685 | 245437 |
| Memtable switches | 1 | 1 |
| Memtable bytes | 0 | 0 |
| Bloom filter bytes | 12512 | 6264 |
| Compression ratio | 0.23030 | 0.23025 |
| Local write latency ms | 1.298 | 0.200 |

LCS levels [1,0,0,0,0,0,0,0,0]; level bytes [87392,0,0,0,0,0,0,0,0]. Both partition estimates 10135, not exact counts. Keyspace write count 20002 includes original accounts table.

Single sequential imports are not a controlled throughput benchmark. Bloom filter configurations may differ; inspect bloom_filter_fp_chance. No comparative write amplification measured. Next repeat identical updates and flushes, observe automatic compaction and level placement.