# PostgreSQL in Blood

This workspace is the incremental Blood rewrite of PostgreSQL. The original C
tree remains alongside it as the compatibility oracle while the rewrite grows.

## Current vertical slices

- `postgres.protocol`: v3.0–3.2 startup, SSL/GSS, cancel, and frame codecs.
- `postgres.protocol` messages: auth, parameter status, row description,
  data row, error fields, ready-for-query, and completion payloads.
- `postgres.protocol` commands: frontend simple and extended command decoding.
- `postgres.sql`: SQL lexer with byte positions and nested comments, integer,
  `double precision`/`float8`, `numeric`/`decimal`, `date`, `time`, `timestamp`,
  `interval`, `bytea`, `json`, `jsonb`, and multidimensional array values
  (including typed literals, `::` casts, scalar/array literal coercion,
  `ARRAY[...]`/`ARRAY[[...]]` expressions, nested array literal
  parsing/quoting, rectangular-shape validation, non-default array lower bounds
  (`[l:u]={...}`), array subscripting/slicing in simple/join/grouped
  projections and WHERE conditions, array metadata/manipulation functions
  (`array_dims`, `array_lower`, `array_upper`, `array_length`, `array_ndims`,
  `cardinality`, `array_append`, `array_prepend`, `array_cat`,
  `array_to_string`, `array_position`, `array_remove`, `array_replace`,
  `array_fill`, `string_to_array`), set-returning `unnest` and `generate_series`
  in constant selects, simple table projections, and simple `FROM` table
  functions with aliases, column aliases, `WHERE`, `ORDER BY`, `LIMIT`, and
  `OFFSET` (array expansion, multi-column zipping, multidimensional
  flattening), `WITH ORDINALITY`, inner/outer/`CROSS`/comma joins against table
  functions, multi-source comma joins with qualified columns, multi-key
  ordering, table functions, `LATERAL` table functions with correlated
  column/arithmetic arguments, correlated `EXISTS`/`NOT EXISTS`, scalar
  subqueries in `WHERE` and simple select lists, `IN`/`NOT IN`/`ANY`/`ALL`
  subqueries, derived tables in `FROM` and joins with aliases and column
  aliases, aggregates/grouping/HAVING over derived tables, select-list
  expressions over derived tables and views, `LATERAL` derived
  tables in `CROSS`/`LEFT`/comma joins, `UNION`/`UNION ALL`/`INTERSECT`/
  `EXCEPT` set operations with precedence and trailing `ORDER BY`/`LIMIT`/
  `OFFSET`, and numeric `avg(integer)` output, element coercion,
  arbitrary-precision decimal comparison/arithmetic with exponent input and
  `numeric(p,s)` typmods (rounding, scale, overflow, protocol type modifiers),
  hex/escape input, microsecond
  precision, interval unit/time/ISO-8601 parsing and interval arithmetic, JSON
  validation, jsonb canonical key ordering and duplicate-key handling,
  JSON/JSONB extraction/key/containment/mutation operators (`->`, `->>`,
  `#>`, `#>>`, `?`, `?|`, `?&`, `@>`, `<@`, `||`, `-`, `#-`), JSON path
  existence operators (`@?`, `@@`) with nested filter predicates, `&&`/`||`/
  `!`, relative path continuation, `last`/`last-N` array indexing, `.*`
  member wildcards, and `.size()`/`.type()`/`.double()`/`.abs()`/`.floor()`/
  `.ceiling()`/`.number()`/`.string()`/`.boolean()`/`.integer()`/`.bigint()`/
  `.decimal()` methods, `starts with` and `like_regex` string predicates
  (alternation, character classes, `\d`/`\w`/`\s` escapes), JSONB functions
  (`jsonb_typeof`,
  `jsonb_array_length`, `jsonb_strip_nulls`, `jsonb_pretty`, `jsonb_set`,
  `jsonb_insert`, `jsonb_build_object`, `jsonb_build_array`, `to_jsonb`,
  `jsonb_path_exists`, `jsonb_path_match`, `jsonb_path_query_first`,
  `jsonb_path_query_array`, set-returning `jsonb_path_query`,
  `jsonb_object_keys`, `jsonb_array_elements`, `jsonb_array_elements_text`
  in select lists and `FROM`, `jsonb_each`/`jsonb_each_text` in `FROM`,
  text-backed `jsonpath` casts), scalar functions (`length`, `char_length`, `octet_length`,
  `lower`, `upper`, `abs`, `coalesce`, `concat`, `substring`, `substr`,
  `left`, `right`, `replace`, `strpos`, `split_part`, `repeat`, `reverse`,
  `initcap`, `lpad`, `rpad`, `starts_with`, `btrim`, `ltrim`, `rtrim`,
  `ascii`, `chr`, SQL-standard `POSITION(... IN ...)`, `SUBSTRING(... FROM ... FOR ...)`,
  `TRIM([BOTH|LEADING|TRAILING] ... FROM ...)`, `nullif`, `greatest`, `least`, `round`, `ceil`/`ceiling`,
  `floor`, `trunc`, `sqrt`, `power`, `mod`, `sign`, `ln`, `log10`, `exp`,
  `format`, `concat_ws`, `quote_ident`, `quote_literal`, `quote_nullable`,
  `translate`,
  `extract`/`date_part` for date/time/timestamp/interval fields,
  `date_trunc` for timestamps, date/timestamp/interval arithmetic,
  timestamp `generate_series`, `regexp_like`) on arbitrary expressions, mixed
  int/float/numeric comparisons,
  projections, predicates, and INSERT expressions, ordering,
  indexes, COPY, extended-query parameters including binary
  numeric/jsonb/interval/array, and WAL/checkpoint persistence) with mixed
  numeric arithmetic, constant
  `SELECT` expressions, positional parameters, and an in-memory database with
  `CREATE TABLE`, multi-table `DROP TABLE [CASCADE]`, `INSERT`, `UPDATE`, `DELETE`,
  `SELECT [DISTINCT|ALL] ... FROM ... [WHERE ...] [ORDER BY ...] [LIMIT ...] [OFFSET ...]`
  with boolean `WHERE` expressions (`AND`/`OR`/`NOT`, parentheses, row
  expressions, `IN`, `BETWEEN`, `LIKE`/`ILIKE`, `IS DISTINCT FROM`, typed
  literals) across single-table, aggregate, `GROUP BY`, and join queries,
  select-list arithmetic/cast/literal/`CASE` expressions with aliases and
  `||` concatenation for text, arrays, and jsonb,
  searched and simple `CASE` in projections, predicates, and updates, multi-key
  `ORDER BY` with expressions, explicit `NULLS FIRST`/`NULLS LAST`, and
  select-list aliases,
  `UPDATE` with row-referencing `SET` expressions and `FROM` sources,
  `DELETE ... USING` other tables, `UPDATE`/`DELETE` with
  boolean `WHERE` expressions (`AND`/`OR`/`NOT`, parentheses, arbitrary
  left-hand expressions, `IN`, `BETWEEN`/`BETWEEN SYMMETRIC`,
  `= ANY (array)`/`<> ALL (array)` quantified predicates,
  `LIKE`/`ILIKE`, POSIX-style regex predicates `~`/`~*`/`!~`/`!~*`,
  `IS DISTINCT FROM`, `IS TRUE`/`FALSE`/`UNKNOWN`, `ISNULL`/`NOTNULL`),
  `INSERT ... VALUES`, `INSERT ... DEFAULT VALUES`, `ON CONFLICT DO NOTHING`/
  `DO UPDATE` with row-referencing `SET` expressions, `EXCLUDED` references,
  and a boolean `WHERE` filter, and `INSERT ... SELECT` (including
  column lists, defaults, filters, ordering, limits, derived tables, and set
  operations),
  `CREATE TABLE AS SELECT` with optional column aliases, `ALTER TABLE`
  `ADD COLUMN`, `DROP COLUMN`, `ALTER COLUMN` defaults/nullability/type
  changes with optional `USING`,
  `ADD`/`DROP CONSTRAINT` for unique/primary/foreign-key/check constraints,
  `RENAME COLUMN`, and `RENAME TO`,
  `RETURNING *`/column projections and row expressions with aliases on
  INSERT/UPDATE/DELETE,
  comparisons (`=`, `<>`, `!=`, `<`, `<=`, `>`, `>=`), `IS NULL`/
  `IS NOT NULL`, `LIKE`/`ILIKE` with `NOT` and `%`/`_`/backslash escapes,
  `IN`/`NOT IN`, `BETWEEN`/`NOT BETWEEN`, `IS [NOT] DISTINCT FROM`, bare
  boolean function predicates,
  column `NOT NULL`,
  `UNIQUE`, `PRIMARY KEY` (including composite table-level keys), `DEFAULT`,
  `CHECK`, column `REFERENCES` and table-level composite `FOREIGN KEY`
  constraints with `ON DELETE`/`ON UPDATE` `CASCADE`/`SET NULL`/`RESTRICT`,
  inner/`LEFT`/`RIGHT`/`FULL` `JOIN ... ON` with
  qualified columns,
  `CREATE [UNIQUE] INDEX`,
  `DROP INDEX`, index-backed equality/range predicates, `COUNT`/`SUM`/`AVG`/
  `MIN`/`MAX` aggregates, aggregate `FILTER (WHERE ...)` clauses,
  `COUNT(DISTINCT ...)`/`SUM(DISTINCT ...)`/`AVG(DISTINCT ...)`,
  multi-column `GROUP BY`, multi-key `ORDER BY`, and
  boolean `HAVING` expressions over aggregates (`AND`/`OR`/`NOT`, parentheses,
  aggregate arithmetic, aggregate-to-aggregate comparisons),
  `COPY ... TO STDOUT` and `COPY ... FROM STDIN` text and CSV formats
  (including `HEADER`, custom `DELIMITER`, and `NULL` strings),
  replication-mode startup with `IDENTIFY_SYSTEM`, `CREATE_REPLICATION_SLOT`/
  `DROP_REPLICATION_SLOT` protocol commands with persisted logical/physical
  slots, continuous `START_REPLICATION` live WAL streaming over
  `CopyBothResponse`/XLogData, and basic `pgoutput` logical streaming for
  INSERT/UPDATE/DELETE/TRUNCATE WAL records (`Begin`/`Relation`/`Insert`/
  `Update`/`Delete`/`Truncate`/`Commit`) with explicit transaction grouping
  across WAL `BEGIN`/`COMMIT` markers, `CREATE`/`DROP PUBLICATION` with column
  lists and row filters with `AND`/`OR`/`NOT`, parentheses, `IS [NOT] NULL`,
  `LIKE`/`ILIKE`, `IN`, and `BETWEEN`, publication
  filter transition handling for UPDATE (update/delete/insert),
  `publication_names` filtering of logical streams, requested LSN
  parsing/stream start positions, and pgoutput option parsing
  (`proto_version`, `binary`, `streaming`, `messages`),
  `TRUNCATE TABLE` with multi-table, `CASCADE`, and transactional rollback support,
  `WITH` and `WITH RECURSIVE` common table expressions (including column lists),
  `CREATE [OR REPLACE] VIEW ... AS SELECT` and `DROP VIEW`,
  `BEGIN`, `COMMIT`, and `ROLLBACK`.
- `postgres.protocol` session: startup handshake, simple-query responses, and
  extended-query `Parse`/`Bind`/`Describe`/`Execute`/`Close`/`Sync`/`Flush`
  with text and basic binary parameters.
- `postgres.sql` MVCC: row versions with `xmin`/`xmax`, transaction status,
  per-statement snapshots, read-committed visibility, aborted-version hiding,
  write-write conflict detection (`40001`), and `VACUUM` dead-version
  reclamation.
- `postgres.sql` storage: append-only checksummed WAL with stable fsyncs
  (or `BLOOD_PG_SYNC=ordered` for ordered-write syncing),
  startup replay, torn/corrupt tail truncation, committed-only transaction
  logging, parameter serialization, and `CHECKPOINT` snapshots with a base LSN
  and WAL compaction.
- `postgresd`: TCP listener serving both simple and extended protocol for real
  `psql`/libpq clients. Each connection runs on its own OS thread with a
  per-session transaction handle, while shared `PersistentDb` access is
  serialized by a mutex. Data is stored in `BLOOD_PG_DATA` (default
  `blood-pgdata`) as `wal.log`. Setting `BLOOD_PG_PASSWORD` enables
  `SCRAM-SHA-256` authentication by default; `BLOOD_PG_AUTH=md5` selects MD5
  challenge-response authentication and `BLOOD_PG_AUTH=password` selects
  `AuthenticationCleartextPassword` instead. Setting `BLOOD_PG_SSL_CERT` and
  `BLOOD_PG_SSL_KEY` to PEM files enables `SSLRequest` → `'S'` upgrade over
  Blood's TLS 1.3 implementation.

This is not yet 1:1 PostgreSQL parity. Parallel MVCC sessions are implemented,
but database access is serialized by one engine mutex (no row-level locking),
and multi-column check expressions, self joins and joins combined with
grouping, lateral sources in multi-source comma join trees, subqueries
across join/group/constant select paths, `ON CONFLICT` conflict `WHERE`/
`ON CONSTRAINT`/exclusion constraints,
`CREATE TABLE AS` constraints/options, other `ALTER TABLE` actions,
mixed
explicit-JOIN and comma join trees, broader set-returning functions,
remaining JSONPath methods and advanced regex features,
additional built-in scalar/string/date functions and
expression coverage, broader SQL features, TLS 1.2, full pgoutput logical
decoding (DDL/arbitrary publication expressions/streaming-in-progress
transactions), PostgreSQL physical WAL-format compatibility and logical
decoding plugins, and broader performance benchmarking against the C server
are still pending.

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

## Comparative benchmark

`bench/compare.py` runs the same `psql` workloads against the Blood server and
a temporary C PostgreSQL cluster, then reports wall time and binary sizes:

```sh
python3 bench/compare.py --blood-bin /tmp/postgresd \
  --psql /path/to/psql --initdb /path/to/initdb --pg-ctl /path/to/pg_ctl \
  --c-postgres-bin /path/to/postgres
```

The harness measures simple selects, table-scan aggregates, indexed lookups,
filtered aggregates with `LIKE`/`BETWEEN`, join selects with `ORDER BY`/`LIMIT`,
ordered top-N queries, expression/CASE filters, and transactional write batches.
Pass `--blood-sync ordered` to benchmark the ordered-write WAL sync mode; the
default `stable` mode uses the strongest flush. It is still far from a complete
PostgreSQL benchmark suite.

## Differential regression corpora

`bench/differential.py` runs the SQL files in `bench/corpus/` against both the
Blood server and a temporary C PostgreSQL cluster and diffs their output:

```sh
python3 bench/differential.py --blood-bin /tmp/postgresd \
  --psql /path/to/psql --initdb /path/to/initdb --pg-ctl /path/to/pg_ctl
```
