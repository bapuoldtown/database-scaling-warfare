# Write skew — doctor availability invariant

Invariant: at least one doctor must remain on duty.

Terminal A transcript: active transaction, SELECT COUNT(*) FROM doctors WHERE on_duty = TRUE returned 2; UPDATE doctors SET on_duty=FALSE WHERE doctor_id=1 returned UPDATE 1; COMMIT succeeded. A's BEGIN/isolation command is not included in the supplied transcript; REPEATABLE READ was instructed.

Terminal B transcript: BEGIN ISOLATION LEVEL REPEATABLE READ; two identical count queries returned 2; UPDATE doctors SET on_duty=FALSE WHERE doctor_id=2 returned UPDATE 1; COMMIT succeeded.

Final SELECT * FROM doctors returned (1,false), (2,false). Final count of on-duty doctors was 0.

Observed invariant violation despite successful commits on different rows, consistent with write skew under snapshot isolation. A's isolation level and precise cross-session timing are not independently established by the transcripts. Next experiment: reset both rows, use explicit SERIALIZABLE in both sessions, and observe serialization failure and retry.