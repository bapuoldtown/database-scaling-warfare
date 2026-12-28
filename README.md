# Database Scaling Warfare

**Learn database engineering and distributed systems through reproducible experiments, failure injection, and evidence-backed architectural decisions.**

## Mission

Start with a single PostgreSQL instance, understand its behavior, then evolve designs through read scaling, write scaling, concurrency control, sharding, replication, consensus, distributed transactions, and recovery.

**Learning contract:** A topic is not marked *experimentally complete* until its commands, actual observations, evidence, explanation, limitations, and interview tradeoffs are recorded. Expected results are not evidence.

## Curriculum

| Mission | Subject | Status |
| --- | --- | --- |
| 01 | Single-node internals: buffer cache, WAL, checkpoints, storage | In progress |
| 02 | Concurrency: MVCC, isolation, locks, SSI, deadlocks | Planned |
| 03 | Read scaling: indexes, replicas, caching, hot keys | Planned |
| 04 | Write scaling: batching, WAL, hotspots, partitions | Planned |
| 05 | Data placement: sharding, hashing, online migration | Planned |
| 06 | Replication and consistency: quorums, CAP, PACELC | Planned |
| 07 | Consensus: Raft, Paxos, leader election | Planned |
| 08 | Time, ordering and causality | Planned |
| 09 | Distributed leases, locks, and fencing | Planned |
| 10 | Distributed transactions: 2PC, Saga, outbox | Planned |
| 11 | Failure detection, gossip, anti-entropy and repair | Planned |
| 12 | Production-scale and multi-region architecture | Planned |

## Latest learning milestone

[Chapter 9 — Distributed transactions, logical clocks and recovery](labs/distributed-transactions/README.md): core hands-on labs closed on 26 December 2026. Actual evidence and limitations are linked there, together with proposed flagship integration work. The table above is the original mission roadmap, not the current completion tracker.

## Visual revision playbook

[Download the animated PowerPoint](docs/revision/Database_Warfare_Animated_Revision.pptx) — 27 editable slides covering 21 visual lessons, from single-node storage and scaling through sharding, consistency, coordination, distributed transactions, and reconciliation. Open in PowerPoint Slide Show mode to see the staged reveals and fade transitions. Lab results are workload-specific; the deck is a revision companion, not a replacement for the detailed evidence.

## Visual cheat sheets: scaling reads and writes

Start with the measured bottleneck, then choose the smallest architectural change that satisfies the latency, capacity and correctness requirements.

### Scaling reads

![Scaling reads quick reference: when to scale, consistency requirements, and the three-stage progression](docs/revision/scaling-reads.svg)

[Source — Scaling Reads quick reference](https://www.hellointerview.com/learn/system-design/patterns/scaling-reads/quick-reference). This illustration paraphrases only the publicly accessible decision and progression sections; the remaining sections require Premium access.

### Scaling writes

![Scaling writes decision diagram: batching, bounded concurrency, hot-row mitigation and sharding](docs/revision/scaling-writes.svg)

**Our lab evidence:** Group commit throughput increased from approximately 357 to 1,990 TPS with concurrent clients; striped counters increased throughput from approximately 357 to 3,333 TPS in our 50-client experiment. Adding a fourth shard with 100 virtual nodes remapped 23.06% of the test keys. These measurements are workload-specific.

The read illustration summarizes the linked public preview; the write illustration and its measurements come from our own labs.

## Recommended external quick references

These Hello Interview guides are excellent companions for system design revision. Our repository complements them with original explanations, executable labs, measured results, and failure scenarios.

| Reference | Use it to revise |
| --- | --- |
| [Scaling Reads — Hello Interview](https://www.hellointerview.com/learn/system-design/patterns/scaling-reads/quick-reference) | Indexes, read replicas, caching, cache invalidation, hot keys and stampedes. |
| [Scaling Writes — Hello Interview](https://www.hellointerview.com/learn/system-design/patterns/scaling-writes/quick-reference) | Capacity planning, partitioning, routing, batching, burst handling and hot-key mitigation. |

**Revision approach:** Identify the bottleneck, choose the simplest appropriate strategy, explain the cost and correctness tradeoffs, then reproduce the behavior in our labs. The linked resources are maintained by Hello Interview; some content requires Premium access.

## Working method

1. State the problem and hypothesis.
2. Run the lab on a **local** database or an explicit educational simulator.
3. Preserve commands, environment, output, timestamps, and failure evidence.
4. Explain the observed behavior and what the experiment **does not** prove.
5. Record alternatives, correctness assumptions, and production tradeoffs.
6. Answer interview checkpoints.
7. Commit incremental notes to this repository.

## Lab starting point

See [Mission 01](missions/01-single-node/README.md). The environment values are user-reported output from a prior local session; subsequent results will be added only when actually observed.

## Suggested local setup (PowerShell)

```powershell
git clone https://github.com/bapuoldtown/database-scaling-warfare.git
cd database-scaling-warfare
git status
docker ps --filter name=mbr-pg-durable
docker exec -it mbr-pg-durable psql -U postgres -d postgres
```

In psql, use `\pset pager off` and start the isolated lab with the commands in Mission 01.

> **Safety:** Never commit passwords, connection strings with credentials, environment secrets, private customer data, or internal infrastructure identifiers. Use synthetic accounts and balances.
