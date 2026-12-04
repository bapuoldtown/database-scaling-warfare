# Evidence 001 — Database and extension setup

Source: learner-provided local psql transcript, December 4, 2026 (exact execution time not supplied).

## Actual terminal output

```text
postgres=# \pset pager off
Pager usage is off.
postgres=# CREATE DATABASE database_warfare;
CREATE DATABASE
postgres=# \c database_warefare
connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  database "database_warefare" does not exist
Previous connection kept
postgres=# \c database_warfare
You are now connected to database "database_warfare" as user "postgres".
database_warfare=# CREATE EXTENSION IF NOT EXISTS pg_buffercache
database_warfare-# CREATE EXTENSION IF NOT EXISTS pageinspect;
ERROR:  syntax error at or near "CREATE"
LINE 2: CREATE EXTENSION IF NOT EXISTS pageinspect;
        ^
database_warfare=# CREATE EXTENSION IF NOT EXISTS pg_buffercache;
CREATE EXTENSION
database_warfare=# CREATE EXTENSION IF NOT EXISTS pg_buffercache;
NOTICE:  extension "pg_buffercache" already exists, skipping
CREATE EXTENSION
database_warfare=# CREATE EXTENSION IF NOT EXISTS pg_walinspect;
CREATE EXTENSION
database_warfare=# \dx
                                    List of installed extensions
      Name      | Version |   Schema   |                         Description
----------------+---------+------------+-------------------------------------------------------------
 pg_buffercache | 1.5     | public     | examine the shared buffer cache
 pg_walinspect  | 1.1     | public     | functions to inspect contents of PostgreSQL Write-Ahead Log
 plpgsql        | 1.0     | pg_catalog | PL/pgSQL procedural language
(3 rows)
```

## Observations and fixes

- Database creation and connection succeeded after correcting `database_warefare` to `database_warfare`.
- A missing semicolon caused psql to accumulate two CREATE statements in its query buffer. The continuation prompt `-#` indicated an unfinished statement.
- `CREATE EXTENSION IF NOT EXISTS` safely skipped an already installed extension on the second attempt.
- `pg_buffercache` 1.5 and `pg_walinspect` 1.1 are verified installed. `pageinspect` is absent from the extension listing; installation remains pending.

## Next checkpoint

```sql
CREATE EXTENSION IF NOT EXISTS pageinspect;
\dx
```

No UPDATE, WAL flush or checkpoint behavior has yet been measured. This evidence verifies setup only.
