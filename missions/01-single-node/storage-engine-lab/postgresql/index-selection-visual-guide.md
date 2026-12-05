# Index selection — visual guide

## B-tree vs BRIN

![B-tree versus BRIN conceptual diagram](assets/btree-vs-brin.svg)

B-tree stores detailed key-to-tuple references. BRIN summarizes physical block ranges, often with minimum and maximum values. BRIN can skip irrelevant ranges when values correlate with physical order, but candidate pages require rechecking. The months in the diagram are illustrative, not actual partitions.

Use B-tree for precise lookups and ordering; consider BRIN for large physically correlated tables and range queries. Compare actual plans, index sizes and write costs before deciding.

BRIN measurements are pending. Earlier validated experiments are in [evidence](evidence/).
