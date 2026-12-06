# Production monitoring: deadlocks and lock waits

## Problem
A service holds an open transaction while waiting for an external dependency. Other requests wait on locks, occupy pooled connections and may cause cascading failure. Unlike a circular wait, this need not be a deadlock.

## Actual observation
Query pg_stat_database for current_database(): database_warfare, deadlocks=1, xact_commit=327, xact_rollback=6, stats_reset blank. These are cumulative database-wide counters; no pre-experiment baseline was captured. The deadlock count is consistent with the reproduced deadlock, not independent attribution of every rollback.

SHOW deadlock_timeout: 1s; lock_timeout: 0; statement_timeout: 0; idle_in_transaction_session_timeout: 0. Zero disables the respective timeout. deadlock_timeout schedules deadlock checking, not a maximum lock wait.

## Production response
Monitor increases in deadlocks, lock wait duration, blockers, transaction age and pool saturation. Use workload-specific lock and statement timeouts, idle transaction safeguards, short transactions, consistent lock ordering and bounded whole-transaction retries for SQLSTATE 40P01. Avoid external calls while holding locks. Timeout values must fit request deadlines; no timeout configuration was changed or experimentally validated here. Python retry implementation pending.

See ../deadlock-guide.md and ../assets/deadlock-prevention.svg for the problem and visual solution.