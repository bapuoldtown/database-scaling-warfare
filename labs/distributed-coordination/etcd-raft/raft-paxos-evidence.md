# Missions 8.1–8.4 — Raft election and Paxos comparison

## Problem
A distributed coordination store must not lose previously committed decisions during leader failure or allow two isolated groups to commit conflicting log histories.

## Raft solution

![Raft election and write flow](assets/raft-protocol-flow.svg)

1. Heartbeats maintain leadership communication. A follower whose election timeout expires may start a new term and become a candidate.
2. RequestVote carries the candidate's term and last log term/index. Each voter grants at most one vote per term, rejecting a candidate whose log is less up-to-date.
3. Majority of configured voters elects a leader. Randomized election timeouts reduce split vote repetition.
4. A client proposal reaches the leader; AppendEntries replicates the log entry. A current-term entry can be committed after majority replication. Earlier-term entries have additional commit restrictions.
5. The leader applies the committed operation and responds; followers subsequently learn the commit index and apply entries.
6. Without majority, no new entry can commit. Old leaders may temporarily believe they are leaders; they cannot commit conflicting entries without a majority. External writes require fencing.

## Term and timers — visualize the election

![Raft term and election timers](assets/raft-term-timers.svg)

A term is a logical election epoch, not a wall-clock duration or revision. A leader sends regular heartbeats (etcd default interval 100 ms); followers reset their election timer upon valid leader communication. The base election timeout defaults to 1000 ms in etcd 3.5; actual election deadlines are randomized. If C times out first, it may seek election in a higher term, vote for itself, and collect a majority (etcd may use pre-vote first). A's later timer can be reset by C's successful election/heartbeats. The illustrated 1200/1600 ms deadlines are examples, not measured values. Election timing depends on network, storage, scheduling and configuration.

Inspect effective startup settings and election messages in PowerShell:
```powershell
docker compose logs --no-color etcd-a etcd-b etcd-c | Select-String 'heartbeat-interval|election-timeout|became leader|became candidate|elected leader'
```

See [etcd tuning](https://etcd.io/docs/v3.5/tuning/). In our evidence we observed terms 2, 3 and 4. The later [actual timestamped timer and vote log evidence](raft-timer-log-evidence.md) confirms 100ms heartbeat interval, 1s base election timeout, PreVote enabled, and observed vote-phase durations; exact countdown and last-heartbeat timestamp remain unavailable. See the [measured evidence diagram](assets/raft-observed-timers.svg).

## Actual lab: December 24, 2026

etcd version 3.5.21; three voting members, no learners. [Reproduce the lab](README.md).

![Actual election and quorum sequence](assets/raft-election.svg)

| Stage | Members | Leader | Term | Raft index / applied index | Evidence |
|---|---|---|---:|---|---|
| Initial | A B C | B | 2 | 9 / 9 on all three | endpoint status |
| Stop B | A C | C | 3 | 11 / 11 on both | endpoint status |
| Majority loss scenario | C | No majority | Not captured | Not captured | write response not supplied |
| Recovery | A B C | C | 4 | 15 / 15 on all three | endpoint status |

Initial write sent to follower A:
```text
etcdctl --endpoints=http://etcd-a:2379 put /warfare/order/1 CREATED
OK
etcdctl --endpoints=http://etcd-c:2379 get /warfare/order/1
/warfare/order/1
CREATED
```
Stopped B, then wrote through A with C elected:
```text
etcdctl --endpoints=http://etcd-a:2379 put /warfare/order/1 CONFIRMED
OK
```
After restarting A and B:
```text
etcdctl --endpoints=http://etcd-c:2379 get /warfare/order/1
/warfare/order/1
CONFIRMED
```
The attempted SHIPPED write's response was not supplied. Final value was CONFIRMED; do not invent a timeout measurement. The subsequent [Raft timer log evidence](raft-timer-log-evidence.md) captures vote responses and pre-vote events. Exact log entries and network partition were not captured; the protocol diagram remains illustrative.

## Paxos: what changes?

Basic Paxos agrees on a single value. Suppose acceptors A, B, C need to choose a configuration value at one consensus slot.

- Prepare: proposer picks a unique increasing ballot n and requests promises.
- Promise: a majority replies promising not to accept lower ballots, reporting its highest previously accepted proposal, if any.
- Accept: proposer must use the value with the highest accepted ballot in the collected responses, if one exists; otherwise it can choose its own value.
- Chosen: majority accepts that proposal. Learners discover the chosen value.

Example: ballot 10 chooses X via A and B. Proposer of ballot 11 receives promises from B and C. B reports accepted X at ballot 10, so the new proposer must propose X rather than its preferred Y. This preserves the already chosen decision through majority intersection and the protocol's value-selection rule. This is one slot, not a mutable key forever.

Multi-Paxos extends the mechanism to multiple log slots with a stable leader/ballot to amortize Prepare across decisions. Both Raft and Paxos are crash-fault consensus protocols, not Byzantine-fault solutions.

| Raft | Paxos / Multi-Paxos |
|---|---|
| Explicit election and replicated log rules | Numbered proposals, promises and acceptance; multi-slot replication via Multi-Paxos |
| Terms | Ballots |
| RequestVote / AppendEntries | Prepare / Promise / Accept / Accepted |
| Log freshness voting and commit restrictions | Previously accepted value adoption |
| etcd | DynamoDB replication groups as described in the 2022 paper |

## Actual Paxos application

[Real Cassandra LWT booking experiment](cassandra-paxos-lwt-evidence.md): Customer A applied=True, Customer B applied=False on the same fresh seat through distinct coordinators. Sequential evidence; protocol internals not traced.

## Interview takeaways

- For fixed 3 voters, quorum remains 2 even when two fail. Membership reconfiguration is a separate consensus operation.
- Committed data survives election; an uncommitted proposal may not. A client timeout cannot by itself determine durable outcome.
- Replication moves data; consensus establishes a safe agreed order and enables a replicated state machine.
- A Raft leader is not necessarily an application leader; etcd is a coordination backend. Patroni and Kubernetes controllers implement their own leadership policy.
- Monitor leader changes, quorum health, proposals pending/failed, commit/apply progress and disk/network latency.
- Choose an odd number of voters in typical deployments to obtain failure tolerance efficiently, with separate failure domains.

References: [Raft paper](https://raft.github.io/raft.pdf), [Paxos Made Simple](https://www.microsoft.com/en-us/research/publication/paxos-made-simple/), [etcd clustering](https://etcd.io/docs/v3.5/op-guide/clustering/).
