# LCS versus STCS — quick revision

STCS groups similarly sized SSTables to avoid unnecessary rewriting. LCS organizes SSTables into levels with non-overlapping decorated partition-key ranges within each level above L0. A point lookup has at most one candidate SSTable per such level, though L0 may overlap and Bloom filters can eliminate additional candidates.

```text
STCS: overlapping ranges (illustrative)
[1--100] [20--80] [30--90] [10--60]
Key 42: four potential candidates

LCS: non-overlapping ranges within each level
L1 [1--30] [31--60] [61--100]
L2 [1--30] [31--60] [61--100]
Key 42: at most one candidate per level
```
Numeric ranges are conceptual, not Cassandra's actual partition ordering. LCS merges overlapping files in the destination level, rewriting data to maintain organization. Generally STCS favors write efficiency and LCS favors read efficiency; workload and configuration matter.

Memory trick: STCS minimizes unnecessary rewriting; LCS minimizes unnecessary searching.

[Actual first-ingestion evidence](evidence/09-strategy-first-ingestion.md) confirms LCS starts in L0. The remaining nine rounds and comparative measurements are pending. No measured write amplification or production performance claim.