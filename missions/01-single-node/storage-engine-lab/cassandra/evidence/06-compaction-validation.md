# Compaction — actual validation

## Commands
```powershell
docker exec warfare-cassandra cqlsh -e "SELECT account_id, balance, WRITETIME(balance) FROM database_warfare.accounts WHERE account_id = 1001;"
docker exec warfare-cassandra nodetool compact database_warfare accounts
docker exec warfare-cassandra nodetool tablestats database_warfare.accounts
docker exec warfare-cassandra find /var/lib/cassandra/data/database_warfare -type f
docker exec warfare-cassandra cqlsh -e "SELECT account_id, balance, WRITETIME(balance) FROM database_warfare.accounts WHERE account_id = 1001;"
```

Both SELECT outputs:
```
 account_id | balance | writetime(balance)
       1001 |    8000 |   1796517569736593
(1 rows)
```

| Metric | Before | After |
|---|---:|---:|
| SSTable count | 2 | 1 |
| Live space (bytes) | 10161 | 5105 |
| Bloom filter space (bytes) | 32 | 16 |
| Off heap memory (bytes) | 72 | 44 |
| Write count | 2 | 2 |
| Memtable cell count | 0 | 0 |
| Memtable switch count | 2 | 2 |

Live space reduced by 5056 bytes (49.76%). After compaction read count 2, reported read latency 1.715 ms, local read latency 1.597 ms, Bloom false positives 0.

Actual files under accounts-a1508650f0b211f1ac66c75e0652e9b9:
```
nb-3-big-Statistics.db
nb-3-big-Index.db
nb-3-big-Summary.db
nb-3-big-Digest.crc32
nb-3-big-Filter.db
nb-3-big-Data.db
nb-3-big-CompressionInfo.db
nb-3-big-TOC.txt
```

## Mental model
Two input SSTables -> merge and reconcile mutations -> new immutable SSTable -> retire old inputs. Both original generations disappeared from the supplied listing. The balance and mutation timestamp were unchanged.

Compaction can reduce read and space amplification while adding background write amplification, CPU and temporary disk requirements. This experiment proves file consolidation and preserved logical value, not measured read speedup, physical write amplification or general storage savings. Individual input file values were not decoded. Zero observed Bloom false positives does not prove perfect accuracy.

Manual major compaction is a controlled lab action, not routine production advice. Restore automatic compaction using nodetool enableautocompaction database_warfare accounts; restoration is pending confirmation.
