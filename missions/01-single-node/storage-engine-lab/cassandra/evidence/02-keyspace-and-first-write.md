# Cassandra keyspace and first write

Actual nodetool status: datacenter1, UN, 172.17.0.3, load 114.68 KiB, 16 tokens, effective ownership 100%, rack1.
CQL connection: cqlsh 6.2.0, Cassandra 5.0.9, CQL spec 3.4.7, native protocol v5.

```sql
CREATE KEYSPACE database_warfare WITH replication = {'class':'NetworkTopologyStrategy','datacenter1':1};
USE database_warfare;
CREATE TABLE accounts (account_id BIGINT PRIMARY KEY, balance BIGINT);
INSERT INTO accounts (account_id,balance) VALUES (1001,10000);
SELECT * FROM accounts;
```
Actual output:
```text
 account_id | balance
------------+---------
       1001 |   10000
(1 rows)
```
Single-node RF1 lab, no high availability. Successful write and read verified; MemTable residency, commit log sync configuration and application SSTable creation not yet measured. Next: nodetool tablestats database_warfare.accounts before and after flush.
