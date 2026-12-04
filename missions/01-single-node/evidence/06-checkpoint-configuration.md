# Checkpoint configuration — actual lab evidence

Observed settings from learner's PostgreSQL session:

| Command | Actual value |
|---|---|
| SHOW checkpoint_timeout; | 5min |
| SHOW max_wal_size; | 1GB |
| SHOW checkpoint_completion_target; | 0.9 |

## Mental model
- checkpoint_timeout: time-based automatic checkpoint interval (idle systems may skip checkpoints).
- max_wal_size: soft WAL size target used to trigger checkpoints earlier under write pressure; not a hard disk usage cap.
- checkpoint_completion_target: pace checkpoint writes over roughly 90% of the expected checkpoint interval. At a five-minute interval this is approximately 270 seconds, not a guaranteed duration.

## Tradeoffs
Frequent checkpoints may increase I/O and full-page WAL images; longer intervals can increase recovery work and WAL storage needs. Spreading checkpoint writes reduces I/O spikes. Tune only after measuring workload.

No settings changed. No checkpoint performance benchmark performed. Next: inspect pg_stat_checkpointer and distinguish timed versus requested checkpoints.
