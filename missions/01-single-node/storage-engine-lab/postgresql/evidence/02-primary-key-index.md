# Experiment 001.2 — Primary key index

## Actual learner output

```sql
SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'accounts';
```

```text
   indexname   |                                   indexdef
---------------+-------------------------------------------------------------------------------
 accounts_pkey | CREATE UNIQUE INDEX accounts_pkey ON public.accounts USING btree (account_id)
(1 row)
```

## Mental model
- PostgreSQL normally creates a unique B-tree index to enforce a primary key.
- The heap contains table rows; the index stores keys and tuple references.
- A second ordinary B-tree index on account_id would generally be redundant.
- The planner can choose a sequential scan for a small table; index existence does not prove index usage.

## Evidence boundary
The catalog confirms the index definition. Physical pages, tuple references, query plans and performance have not yet been inspected in this experiment.
