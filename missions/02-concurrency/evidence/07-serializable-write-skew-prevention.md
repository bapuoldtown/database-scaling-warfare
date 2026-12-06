# SERIALIZABLE prevents write skew

Actual A: initial doctors (1,true),(2,true); BEGIN ISOLATION LEVEL SERIALIZABLE; count on duty 2; UPDATE doctors SET on_duty=FALSE WHERE doctor_id=1; UPDATE 1; COMMIT.

Actual B: BEGIN ISOLATION LEVEL SERIALIZABLE; count on duty 2; UPDATE doctors SET on_duty=FALSE WHERE doctor_id=2;

```text
ERROR: could not serialize access due to read/write dependencies among transactions
DETAIL: Reason code: Canceled on identification as a pivot, during write.
HINT: The transaction might succeed if retried.
```

B prompt =!# (failed transaction). COMMIT returned ROLLBACK.

Observed SSI abort during write. Expected SQLSTATE 40001, not explicitly printed. Predicate locks/dependency tracking are conceptual explanation, not directly inspected. Final count expected 1 but not yet queried. Retry must restart entire transaction and re-evaluate count > 1; blindly repeating UPDATE can violate the business invariant even under SERIALIZABLE. No retry result yet captured.