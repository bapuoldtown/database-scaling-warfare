# Strategy 13 — Table partitioning

GPS scenario: 20,000 events/s implies 1.728 billion/day at constant rate. Partitioning divides a logical table into physical child tables on the same node.

![Partitioning strategies](../assets/table-partitioning.svg)

Range: date retention and pruning; hash: distribute distinct keys, not a single hot key; list: known categories, skew possible; composite: range then hash. Smaller local indexes may improve locality, but CPU, storage and WAL remain shared. Partitioned-table unique/primary constraints must include partition key columns. Excess partitions add planning/maintenance overhead. Missing matching partition rejects inserts unless a default exists. Drop/detach old partitions with appropriate locking and retention safeguards.

Prior lab observed daily range partition pruning and out-of-range rejection. No new composite partition benchmark yet. Proposed next validation: inspect actual routing using tableoid and EXPLAIN. Do not infer throughput gains without measurement.
