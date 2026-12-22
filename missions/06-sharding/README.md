# Mission 06 — Sharding and data placement

Dedicated to Baba Khatu Shyam 🙏

A database can only handle so much write traffic. Split ownership across physical databases, choose a balanced shard key, and safely move data when new capacity arrives.

![How sharding and migration work](assets/sharding-flow.svg)

## Learn by running

[Complete Python lab and script-by-script explanation](../../labs/write-scaling/sharding-warfare/README.md) — Docker Compose, schema, uv commands, source code and regression tests.

## What our actual lab demonstrated

| Experiment | Observed result | Lesson |
|---|---|---|
| [Region vs driver shard key](evidence/01-shard-key-distribution.md) | Region: 8,000 / 1,500 / 500; modulo: 3,333 / 3,334 / 3,333 | Pick a shard key with workload balance in mind |
| [Modulo remapping](evidence/02-modulo-remapping.md) | 74.99% remapped | Changing N causes broad redistribution |
| [Consistent hashing and virtual nodes](evidence/03-consistent-hashing-virtual-nodes.md) | 35.36% remapped with 1 token; 23.06% with 100 tokens | Stable token positions minimize movement; more tokens improve expected balance |
| [Physical shard migration](evidence/04-physical-shard-migration.md) | 2,306 copied; 10,000 unique final rows; zero missing, duplicate or incorrect placement | Change ownership only with verified physical data movement |

**Interview takeaway:** consistent hashing decides where a record should live. Migration moves the record there. Virtual nodes are logical placement tokens, not physical capacity.

For online migrations, this offline lab is only a starting point: concurrent write capture, routing cutover, fencing and reconciliation are separate correctness problems.
