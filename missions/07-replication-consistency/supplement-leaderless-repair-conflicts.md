# Chapter 7 supplement — Surviving replica disagreement

Scope: design and conceptual walkthrough, not measured Cassandra/Dynamo experiments. Examples are illustrative.

## 1. Leaderless replication and quorum

A coordinator sends a client's operation to replicas that own the same key; there is no permanent leader for that key's ordinary reads/writes. N is the replication factor, W the required write acknowledgements, R the required read responses.

Example: N=3, W=2, R=2. A and B store version 2, C still has version 1. A read from B and C intersects the successful write set. With correct version reconciliation this can find version 2. Fixed-set overlap (R+W>N) alone does not imply linearizability in the presence of concurrency, partial/failed writes or changing replica sets.

## 2. Sloppy quorum and hinted handoff

Original Dynamo example: key belongs on A, B, C. A and B are unreachable. C and a fallback D accept the update (W=2); D temporarily holds A's intended copy and a hint identifying A. When A returns, D delivers it. B still needs catch-up. A strict W=2 over A/B/C would fail; accepting temporary substitutes increases availability but can break the usual fixed-set quorum intersection. This is not a universal property of all leaderless stores.

Cassandra differs: coordinators record hints for unavailable intended replicas; hints are best-effort. Ordinary QUORUM does not count a hint as a replica acknowledgement. Cassandra's ANY write consistency can accept a hint.

## 3. Three repair paths

| Mechanism | Trigger | Example | Trade-off |
|---|---|---|---|
| Hinted handoff | Missed write | Deliver pending update to recovered A | Temporary hints may expire or be lost |
| Read repair | Read observes divergent replicas | B=v2, C=v1; reconcile and repair C | Extra read-path work, may miss unread keys |
| Anti-entropy repair | Scheduled/explicit synchronization | Compare shared token ranges and stream differences | Background I/O, network and operational cost |

Merkle tree example: each leaf hashes a key/range, parents hash their children. Compare roots; if they differ, descend only into differing branches. Transfer/repair the divergent records, not the entire data set. Hashes identify discrepancies, not which value is semantically correct.

## 4. Conflict resolution

Two regions concurrently update the same shopping cart. A adds a book and B adds a pen.

- Last-write-wins (LWW): choose by timestamp with deterministic tie-breaking. Simple, but may discard an independent update and clock skew may select an unintuitive winner. Cassandra uses timestamp-based reconciliation.
- Application merge: retain both concurrent versions when detected, then apply domain rules. Vector clocks can distinguish causally ordered and concurrent versions; covered in Chapter 8.
- CRDT: data type with deterministic convergence rules. A grow-only set merges via union, preserving both independent additions. It cannot support removal without a different data type. A grow-only counter tracks increments separately per replica, merges each component with max, and sums components. Repeated delivery of the same state does not duplicate counts. Convergence alone cannot enforce a cross-replica balance or stock constraint.

## 5. Session guarantees and bounded staleness

| Guarantee | Example |
|---|---|
| Read-your-writes | Change Delhi to Bengaluru, then see Bengaluru |
| Monotonic reads | After seeing Shipped, do not return to an older Processing version |
| Monotonic writes | A session's writes are applied in its order |
| Writes-follow-reads | A comment/reply depends on the post already read; observers respecting causality see the post before the reply |
| Consistent prefix | See an ordered sequence without missing earlier entries |
| Bounded staleness | Contract bounds lag in time and/or versions; wait, route or throttle if the bound cannot be honored |

Implementation choices: retain session/dependency watermarks; route to eligible replicas, wait within deadline or use a valid primary. Multi-key/multi-shard causality needs richer dependency tracking than a standalone PostgreSQL LSN.

## Interview checkpoints

- Why does sloppy quorum weaken strict read/write overlap? Because temporary participants may differ from the fixed home replicas.
- Why is read repair insufficient? Keys not read may stay divergent; schedule anti-entropy repair.
- Why not LWW for concurrent cart additions? A whole-cart overwrite can lose an independent update; use operation-aware merging, with explicit remove semantics.
- Why not CRDT for debiting the same balance independently? Convergence does not by itself preserve the nonnegative-balance invariant; use ownership, reservations/escrow or coordination as appropriate.

## References

- [Original Dynamo paper](https://www.amazon.science/publications/dynamo-amazons-highly-available-key-value-store)
- [Cassandra architecture](https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html)
- [Cassandra hints](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/hints.html)
- [Cassandra read repair](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/read_repair.html)
- [Cassandra repair](https://cassandra.apache.org/doc/stable/cassandra/managing/operating/repair.html)
- [CRDT survey](https://arxiv.org/abs/1805.06358)
- [Session guarantees paper](https://ieeexplore.ieee.org/document/331722/)
- [Cosmos DB consistency models](https://learn.microsoft.com/azure/cosmos-db/consistency-levels)

Real multi-node quorum, hinted handoff and repair benchmarks remain deferred.
