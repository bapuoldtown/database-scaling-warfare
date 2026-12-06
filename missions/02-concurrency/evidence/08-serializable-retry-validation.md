# Serializable retry validation

Following the serialization failure in evidence 07, Terminal B reported an active transaction and SELECT COUNT(*) FROM doctors WHERE on_duty=TRUE returned 1.

```sql
UPDATE doctors SET on_duty=FALSE WHERE doctor_id=2 AND (SELECT COUNT(*) FROM doctors WHERE on_duty=TRUE)>1;
```
Actual UPDATE 0; COMMIT succeeded. Final SELECT * FROM doctors returned (2,true), (1,false). The invariant is preserved. The retry BEGIN command is not included in this transcript; SERIALIZABLE was instructed. This validates business-condition reevaluation and successful commit, not an automated retry implementation or measured retry performance.