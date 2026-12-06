# Lost update under READ COMMITTED

Actual Terminal A reset account 1001 to 10000, began READ COMMITTED, selected balance 10000 xmin 19790, updated absolute balance to 8000 (UPDATE 1), committed.

Actual Terminal B began READ COMMITTED, selected balance 10000 xmin 19790, updated absolute balance to 7000 (UPDATE 1), committed. Final SELECT returned account 1001 balance 7000.

Simulated withdrawals 2000 and 3000 should produce 5000. Actual 7000 demonstrates lost deduction of 2000. Both sessions observed the same original row version. Absolute assignments based on stale application reads can overwrite committed changes despite row locking. Next: atomic relative UPDATE, xmin CAS, explicit version and pessimistic locking. No concurrent wait latency measured.