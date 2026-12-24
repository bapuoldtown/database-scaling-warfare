# Actual Raft heartbeat, election timer and vote evidence

Source: learner's uploaded PowerShell log transcript, 24 Dec 2026, etcd 3.5.21. Timestamps are UTC from etcd's JSON logs. Selected messages below are transcribed with terminal line-wrap whitespace normalized; they are evidence excerpts, not a reconstructed packet trace.

## 1. Effective configuration on all three nodes

| Member | Startup log timestamp (UTC) | heartbeat-interval | election-timeout | pre-vote |
|---|---|---|---|---|
| C | 01:22:01.272938 | 100ms | 1s | true |
| B | 01:22:01.698283 | 100ms | 1s | true |
| A | 01:22:02.242574 | 100ms | 1s | true |

Selected startup fields:
```json
{"heartbeat-interval":"100ms","election-timeout":"1s","pre-vote":true,"initial-election-tick-advance":true}
```

Bootstrap log on A at 01:22:03.515693 and B at 01:22:03.531281:
```text
initialized peer connections; fast-forwarding election ticks
forward-ticks: 8
forward-duration: 800ms
election-ticks: 10
election-timeout: 1s
active-remote-members: 2
```
The above is a normalized field excerpt. 100ms heartbeat interval and 1s base election timeout are configured settings, not observed exact per-follower heartbeat gaps or randomized countdowns. Startup includes tick advancement.

Member ID mapping: A=9696e4f7d98d9eab, B=bdd2939e700c61a5, C=e522ed50c9b09bf8.

## 2. Actual election events

| Event | Initial election | Stop B / handoff | Recovery |
|---|---|---|---|
| Election begins | 01:22:03.638673 | 01:25:10.936433 | 01:33:19.303442 |
| Pre-candidate | B, term 1, 01:22:03.638758 | Not present in supplied transition | C, term 3, 01:33:19.303517 |
| Candidate | B, term 2, 01:22:03.640151 | C, term 3, 01:25:10.936521 | C, term 4, 01:33:19.305794 |
| Majority vote response | 01:22:03.645885 | 01:25:10.942209 | 01:33:19.313107 |
| Became leader | B, term 2, 01:22:03.645917 | C, term 3, 01:25:10.942241 | C, term 4, 01:33:19.313132 |
| Candidate-to-leader elapsed (same node log timestamps) | 5.766ms | 5.720ms | 7.338ms |

Initial election: B received a pre-vote from itself and C, then real votes from itself and C. Two votes, zero rejections. B became leader in term 2.

Stop B transition: C entered candidacy at term 3, received its own vote and A's vote, and became leader. B also logged becoming follower at term 3 during the stop window. This is compatible with graceful leadership transfer/stop; the initiating message was not captured in this filtered transcript. Do not assume a full heartbeat timeout or equate 5.720ms with outage detection or end-to-end failover.

Recovery: C received pre-votes from itself and B, then candidate votes from itself and A, and became leader term 4.

Selected log messages from stop B (UTC):
```text
01:25:10.936433 C is starting a new election at term 2
01:25:10.936521 C became candidate at term 3
01:25:10.936598 C received MsgVoteResp from C at term 3
01:25:10.942109 C received MsgVoteResp from A at term 3
01:25:10.942209 C has received 2 MsgVoteResp votes and 0 vote rejections
01:25:10.942241 C became leader at term 3
```
Member aliases substituted for IDs for readability; message wording otherwise normalized for wrapped console output.

## 3. Quorum loss and pre-vote: real evidence

C stepped down and lost leadership at 01:31:14.815246, term 3. First pre-election attempt started at 01:31:16.314740. It repeatedly entered pre-candidate state at term 3, without advancing the term. There were 82 starts before 01:33:19, as counted from the provided timestamped messages; median interval between those starts was 1.500014s. The last before recovery was 01:33:17.804398. These observed periodic election attempts are not a measurement of network heartbeat gaps.

```text
01:31:14.815246 raft.node: C lost leader C at term 3
01:31:16.314740 C is starting a new election at term 3
01:31:16.314797 C became pre-candidate at term 3
01:31:17.813367 C is starting a new election at term 3
01:31:17.813435 C became pre-candidate at term 3
... 78 more intermediate attempts omitted ...
01:33:17.804398 C is starting a new election at term 3
01:33:17.804477 C became pre-candidate at term 3
```

Pre-vote tests whether enough members would support a new election before incrementing the actual term. In the observed no-majority period C remained stuck in term 3. This avoids needless term inflation and disruption from isolated members. Upon recovery, a majority pre-vote succeeded, C advanced to term 4 and won the actual election.

```text
01:33:19.303517 C became pre-candidate at term 3
01:33:19.305742 C has received 2 MsgPreVoteResp votes and 0 vote rejections
01:33:19.305794 C became candidate at term 4
01:33:19.313107 C has received 2 MsgVoteResp votes and 0 vote rejections
01:33:19.313132 C became leader at term 4
```

Final endpoint status: all nodes term 4, Raft index 15, applied index 15; C leader, A/B followers.

![Actual timer and vote evidence](assets/raft-observed-timers.svg)

## Reproduce
```powershell
docker compose logs --no-color etcd-a etcd-b etcd-c |
    Select-String 'heartbeat-interval|election-timeout'
docker compose logs --no-color --timestamps etcd-a etcd-b etcd-c |
    Select-String 'starting a new election|became candidate|became pre-candidate|became leader|became follower|elected leader|lost leader|MsgVoteResp|MsgPreVoteResp'
```

## Staff-engineering implications

Configured timing parameters balance detection speed and false elections. Monitor leader changes, quorum health, request latency, peer RTT and storage delays. Pre-vote limits term inflation when an isolated member cannot secure support. A successful vote phase is not the same as overall failover latency. Exact last-heartbeat timestamp and actual randomized timer countdown were not exposed by the captured logs. The earlier quorum-loss write response still was not provided.
