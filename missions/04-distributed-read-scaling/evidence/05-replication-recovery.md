# Replica convergence

Following the stale-read experiment in evidence/04-replication-lag.md, executed `SELECT pg_wal_replay_resume();` on pg-lab-standby successfully. Subsequent `SELECT * FROM read_scaling_products;` returned product_id=1, price=800, matching the primary's previously observed committed price. Before replay resumed the replica returned 1000.

This validates convergence for the tested record after artificial replay pause. No measured recovery duration, natural lag distribution, or general availability guarantee. The earlier evidence file's pending recovery is resolved by this record.
