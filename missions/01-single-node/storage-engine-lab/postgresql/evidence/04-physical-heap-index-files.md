# Experiment 001.4 — Physical heap and index files

## Actual learner output

```text
PS C:\k8s-lab> docker exec mbr-pg-durable ls -lh /var/lib/postgresql/data/base/49312/49374 /var/lib/postgresql/data/base/49312/49377
-rw------- 1 postgres postgres 8.0K Dec  4 00:54 /var/lib/postgresql/data/base/49312/49374
-rw------- 1 postgres postgres  16K Dec  4 00:41 /var/lib/postgresql/data/base/49312/49377
```

## Interpretation
With the previously observed 8192-byte block size, the heap main file contains one page and the B-tree main file contains two pages. Earlier bt_metap output identified root block 1 at level 0; block 0 is the B-tree metadata page. This verifies separate physical relation files.

## Staff-level takeaway
Indexes consume storage and buffer capacity and require maintenance in exchange for efficient access paths. The observed 2:1 index-to-heap main-file ratio is specific to this tiny relation and initial page allocation, not a general rule. These are apparent file sizes, not total relation footprint or measured physical disk allocation. No performance benchmark has been performed.

## Next step
Inspect leaf metadata and tuple references with bt_page_stats and bt_page_items.
