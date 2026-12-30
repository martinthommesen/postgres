# PostgreSQL in Blood

This workspace is the incremental Blood rewrite of PostgreSQL. The original C
tree remains alongside it as the compatibility oracle while the rewrite grows.

## Current vertical slices

- `postgres.protocol`: v3.0–3.2 startup, SSL/GSS, cancel, and frame codecs.
- `postgres.protocol` messages: auth, parameter status, row description,
  data row, error fields, ready-for-query, and completion payloads.
- `postgres.protocol` commands: frontend simple and extended command decoding.
- `postgres.sql`: SQL lexer with byte positions and nested comments, plus
  constant `SELECT` expression evaluation with PostgreSQL type metadata.
- `postgres.protocol` session: startup handshake and simple-query responses.
- `postgresd`: TCP listener implementing startup and simple-query `SELECT`
  for real `psql`/libpq clients.

This is not yet 1:1 PostgreSQL parity. Catalogs, DDL/DML, transactions, MVCC,
storage, WAL, authentication, TLS, extended-query execution, COPY, replication,
and the remaining SQL surface are still pending.

## Verify

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test
blood lint
blood build postgresd.main -o /tmp/postgresd
BLOOD_PG_PORT=55432 /tmp/postgresd
psql -h 127.0.0.1 -p 55432 -U postgres -d postgres -X -A -t \
  -c "SELECT 1, 2 + 3 * 4 AS total, 'hello' AS greeting, NULL"
```
