# Experiment 001.1 — PostgreSQL access methods

## Objective
Identify installed table and index access methods.

## Actual learner output

```sql
SELECT amname, amtype FROM pg_am;
```

```text
 amname | amtype
--------+--------
 heap   | t
 btree  | i
 hash   | i
 gist   | i
 gin    | i
 spgist | i
 brin   | i
(7 rows)
```

## Mental model
- Heap stores table rows.
- Indexes provide alternative access paths to data.
- `t` denotes a table access method; `i` denotes an index access method.
- No LSM access method is registered in this instance. Standard PostgreSQL does not provide a native LSM storage engine.

## Interpretation
B-tree supports equality and range access; hash supports equality; GIN is useful for inverted indexing; GiST and SP-GiST support specialized search structures; BRIN summarizes block ranges and is useful for physically correlated data. These are conceptual capabilities, not performance measurements from this experiment.

## Status
Catalog inspection validated by learner output. Physical B-tree inspection and performance experiments pending.
