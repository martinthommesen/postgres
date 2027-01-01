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
  slots (atomic durable slot files, monotonic slot LSN advancement from
  standby status updates, corrupt-slot detection), continuous
  `START_REPLICATION` live WAL streaming over `CopyBothResponse`/XLogData,
  and `pgoutput` logical streaming for INSERT/UPDATE/DELETE/TRUNCATE WAL
  records (`Begin`/`Relation`/`Insert`/`Update`/`Delete`/`Truncate`/`Commit`,
  plus `StreamStart`/`StreamStop`/`StreamCommit`/`StreamAbort` for explicit
  transactions when `streaming` is `on`/`parallel`, with protocol-4 parallel
  abort LSN/time fields) with explicit transaction grouping across WAL
  `BEGIN`/`COMMIT`/`ABORT` markers, `CREATE`/`DROP`/`ALTER PUBLICATION`
  (`ADD`/`DROP`/`SET TABLE`, `SET (publish_generated_columns = ...)`,
  `RENAME TO`) with column lists, row filters evaluated by the SQL engine
  (`AND`/`OR`/`NOT`, NULL three-valued semantics, `IS [NOT] NULL`,
  `LIKE`/`ILIKE`, `IN`, `BETWEEN`, arithmetic, functions, `IS DISTINCT FROM`,
  etc.), and `publish_generated_columns` (`none`/`stored`), historical
  publication metadata replayed alongside DDL schema changes from the
  checkpoint base snapshot and WAL (including table/column renames and dropped
  tables), publication filter transition handling for
  UPDATE (update/delete/insert), multi-publication union semantics,
  `publication_names` filtering and validation, requested LSN parsing/stream
  start positions, and pgoutput option parsing/validation (`proto_version`
  1–4, `binary`, `streaming` `off`/`on`/`parallel` including boolean
  spellings, `messages`, `two_phase`, `origin`, quoted publication names),
  binary type-send tuple encoding, relation/type metadata with replica
  identity modes (`DEFAULT`/`NOTHING`/`FULL`/`USING INDEX` set via
  `ALTER TABLE ... REPLICA IDENTITY`), identity attribute flags and old-key
  `K` vs full old `O` tuples for UPDATE/DELETE, composite primary-key identity,
  no-key UPDATE/DELETE suppression, generated columns excluded by default and
  published via column lists or `publish_generated_columns = stored`,
  TRUNCATE cascade/restart flags, clone-diff decoding for INSERT
  defaults/SELECT/`ON CONFLICT`, UPDATE expressions/`FROM`/`RETURNING`, DELETE
  `USING`, CTE-wrapped INSERT, and cascaded foreign-key side effects on other
  tables as multi-operation transactions; public logical decode events and a
  text output plugin plus a built-in `test_decoding` output plugin; logical
  message WAL records emitted via `PersistentDb.emit_logical_message` or the
  SQL-callable `pg_logical_emit_message(transactional, prefix, content[, flush])`
  with constant/parameter arguments (transactional messages join explicit
  transaction batches; non-transactional messages are written immediately) and
  exposed when `messages` is enabled,
  slot `restart_lsn`/`confirmed_flush_lsn` visibility in
  `pg_replication_slots`, and checkpoint compaction that retains WAL for
  behind slots while keeping a replayable checkpoint base for new slots,
  `TRUNCATE TABLE` with multi-table, `CASCADE`, and transactional rollback support,
  `WITH` and `WITH RECURSIVE` common table expressions (including column lists),
  `CREATE [OR REPLACE] VIEW ... AS SELECT` and `DROP VIEW`,
  dollar-quoted bodies (`$$...$$`/`$tag$...$tag$`), `CREATE [OR REPLACE] FUNCTION`
  (`LANGUAGE SQL|plpgsql`, `RETURNS TABLE`/`SETOF`, `STRICT`,
  `IMMUTABLE`/`STABLE`/`VOLATILE`), `DROP FUNCTION`, SQL-body functions with
  argument substitution, recursive SQL/PL/pgSQL functions, user functions in
  expressions/`WHERE`/`INSERT`/aggregates/joins and set-returning functions in
  `FROM`/`LATERAL` joins, practical PL/pgSQL (`DECLARE` variables and defaults,
  assignment, `IF`/`ELSIF`/`ELSE`, `LOOP`/`WHILE`/`FOR`, `EXIT`/`CONTINUE`,
  `RETURN`/`RETURN NEXT`/`RETURN QUERY`, `RAISE`, `PERFORM`, `SELECT INTO`,
  nested blocks with `EXCEPTION` handling), `CREATE [OR REPLACE] PROCEDURE`,
  `CALL`, `DROP PROCEDURE`, `DO`, `CREATE TRIGGER` (`BEFORE`/`AFTER`/`INSTEAD OF`
  for `INSERT`/`UPDATE`/`DELETE`/`TRUNCATE`, row/statement granularity, `WHEN`,
  `UPDATE OF`, `EXECUTE FUNCTION`/`PROCEDURE`), trigger functions using
  `NEW`/`OLD`/`TG_OP`/`TG_TABLE_NAME`/`TG_WHEN`, `DROP TRIGGER`, `INSTEAD OF`
  view DML, WAL/checkpoint/transactional persistence, and `pg_proc`/`pg_trigger`
  catalog rows with `pg_get_triggerdef`, `pg_get_function_arguments`, and
  `pg_get_function_result`,
  `BEGIN`, `COMMIT`, and `ROLLBACK`.
- `postgres.sql` joins, subqueries, grouping, and windows: self joins with
  aliases/qualified columns and duplicate-alias rejection (`42712`); general
  FROM trees mixing explicit JOIN chains and comma joins, `USING`/`NATURAL`
  joins with coalesced output columns, equality hash-join fast paths for
  inner/left/right/full joins with single/multi-key int, text, bool, date,
  time and timestamp keys, residual `ON` predicates, inner-join `WHERE`
  pushdown, and fast paths for simple `WHERE` comparisons and projected
  `ORDER BY` expressions, `LATERAL` table functions and derived
  tables (including correlated subquery arguments); joins combined with
  `GROUP BY` expressions/ordinals, aggregates/`FILTER`/`DISTINCT`, `HAVING`,
  and multi-key `ORDER BY`; scalar/`IN`/`NOT IN`/`ANY`/`ALL`/`EXISTS`/`NOT EXISTS`
  subqueries across join, grouped, and constant select paths including
  correlated references to multiple joined tables and outer aggregates in
  grouped subqueries; window functions (`row_number`, `rank`, `dense_rank`,
  `ntile`, `percent_rank`, `cume_dist`, `lag`, `lead`, `first_value`,
  `last_value`, `nth_value`, and window aggregates) with `PARTITION BY`,
  `ORDER BY`, named `WINDOW` clauses, `FILTER`, `ROWS`/`RANGE`/`GROUPS`
  frames and `EXCLUDE` options, PostgreSQL default-frame/peer semantics,
  evaluation after `WHERE`/`GROUP BY`/`HAVING` and before
  `DISTINCT`/`ORDER BY`/`LIMIT`, and windows over grouped joins, derived
  tables, table functions, CTEs, views, set operations, and constant selects
  with extended-protocol `Describe` metadata.
- `postgres.sql` DML and query syntax parity: `MERGE INTO target [AS alias]
  USING source [AS alias] ON condition` with ordered `WHEN MATCHED [AND cond]`
  (`UPDATE SET`/`DELETE`/`DO NOTHING`), `WHEN NOT MATCHED [BY TARGET] [AND cond]`
  (`INSERT`/`DO NOTHING`), and `WHEN NOT MATCHED BY SOURCE [AND cond]`
  (`UPDATE SET`/`DELETE`/`DO NOTHING`) clauses, table and derived sources,
  `RETURNING` target/source columns, stars, aliases and expressions, duplicate
  match detection (`21000`), unreachable-clause/assignment/SQLSTATE diagnostics,
  and MVCC/constraint/WAL integration; `SELECT DISTINCT ON (expr, ...)` across
  single-table, join, derived, grouped and window queries with PostgreSQL row
  selection, NULL handling, `ORDER BY` prefix validation (`42P10`), aliases,
  ordinals, expressions, `LIMIT`/`OFFSET`, and `SELECT DISTINCT` compatibility;
  `GROUP BY GROUPING SETS (...)`, `ROLLUP (...)`, `CUBE (...)`, `GROUP BY ()`,
  mixed/composite/expression/duplicate grouping sets, `GROUPING(col, ...)`
  bitmasks with SQL NULL semantics, and `HAVING`/`ORDER BY`/aggregate
  `FILTER`/window interaction; `TABLE [ONLY] name` shorthand in top-level,
  derived, CTE and set-operation queries; and full constant `SELECT`
  predicate/function comparison evaluation (`pg_backend_pid() > 0`, boolean
  predicates, scalar function calls and typed comparisons).
- `postgres.sql` DDL and constraints: partial unique indexes and equality
  `EXCLUDE ... WITH =` constraints (with optional `WHERE`), multi-column and
  row-level `CHECK` expressions with SQL NULL semantics, `NOT VALID` checks and
  foreign keys plus `VALIDATE CONSTRAINT`, conflict-target `WHERE` predicates
  and `ON CONSTRAINT` targets for `ON CONFLICT`, `CREATE TABLE AS SELECT` with
  column aliases/`WITH (...)`/`WITH [NO] DATA`/table options,
  `CREATE TABLE ... LIKE ... [INCLUDING ...]`, `GENERATED ... AS IDENTITY`
  and `GENERATED ALWAYS AS (...) STORED` columns,
  `ALTER TABLE` column defaults/nullability/type changes with `USING` and
  identity `RESTART`, `ADD`/`DROP CONSTRAINT` (including `IF EXISTS`) for
  unique/primary/foreign-key/check/exclusion constraints, `RENAME COLUMN`,
  `RENAME CONSTRAINT`, and `RENAME TO`; `CREATE SCHEMA [IF NOT EXISTS]
  [AUTHORIZATION ...]`, `DROP SCHEMA [IF EXISTS] [CASCADE|RESTRICT]`,
  schema-qualified table/view/index/sequence names with `search_path`
  resolution and `current_schema`/`current_schemas`/`SET search_path`/
  `SET SCHEMA`/`SHOW search_path`; sequences (`CREATE SEQUENCE
  [IF NOT EXISTS]` with `AS`/`INCREMENT`/`MINVALUE`/`MAXVALUE`/`START`/
  `CACHE`/`CYCLE`/`OWNED BY`, `ALTER SEQUENCE` options/`RESTART`/`RENAME`/
  `SET SCHEMA`, `DROP SEQUENCE [IF EXISTS]`, `nextval`/`currval`/`setval`/
  `lastval` including per-row evaluation, `DEFAULT nextval(...)`, and
  non-transactional sequence state); materialized views (`CREATE
  MATERIALIZED VIEW [IF NOT EXISTS] ... AS SELECT ... [WITH [NO] DATA]`,
  `REFRESH MATERIALIZED VIEW [WITH [NO] DATA]`, `DROP MATERIALIZED VIEW
  [IF EXISTS]`); `SELECT ... INTO [TEMP|TEMPORARY|UNLOGGED]`; `TABLE [ONLY]`
  shorthand; and temporary tables with session-isolated namespaces,
  `ON COMMIT PRESERVE/DELETE ROWS/DROP`, and cleanup on session release.
- `postgres.sql` functions, JSONPath, and regex: set-returning
  `string_to_table`, `regexp_split_to_table`, `regexp_matches`, and
  `generate_subscripts` in `FROM`/joins; JSONPath methods
  (`numeric`, `date`, `time`, `time_tz`, `timestamp`, `timestamp_tz`,
  `datetime`, `keyvalue`), array slices, index unions, recursive descent
  (`.**`, `.**{level}`), path variables, `exists(...)`, three-valued
  `is unknown`, `starts with`/`like_regex` predicates and POSIX classes;
  SQL/JSON `JSON_OBJECT`/`JSON_ARRAY` constructors and
  `JSON_VALUE`/`JSON_QUERY`/`JSON_EXISTS`; `regexp_replace`, `regexp_match`,
  `regexp_split_to_array`, `regexp_count`, `regexp_substr`, `bit_length`,
  `to_hex`/`to_bin`/`to_oct`, `num_nulls`/`num_nonnulls`, `gcd`/`lcm`/`div`,
  `cbrt`, `log`, trigonometric functions, `degrees`/`radians`/`pi`,
  `width_bucket`, `scale`/`min_scale`/`trim_scale`, `make_date`/`make_time`/
  `make_timestamp`/`make_interval`, `isfinite`, `justify_*`, `date_bin`, and
  `to_json`/`array_to_json`/`json_typeof`/`json_array_length`/`json_strip_nulls`
  plus JSONPath `_tz` variants.
- `postgres.sql` query tails: `ORDER BY` expressions, output aliases and
  ordinals over `VALUES` and set operations, with `NULLS FIRST`/`LAST` and
  ambiguity/position diagnostics (`42702`, `42P10`, `42703`, `0A000`);
  `LIMIT`/`OFFSET`/`FETCH FIRST|NEXT ... ROW|ROWS ONLY` in either order
  including `OFFSET n ROWS`, omitted/`NULL`/`ALL` limits, numeric rounding,
  and unknown-literal bigint coercion; Parse-time validation for missing
  arguments, duplicate clauses, trailing tokens, invalid `ORDER BY` terms and
  non-integer constants, with SQLSTATE parity (`42601`, `22P02`, `42804`,
  `2201W`/`2201X` at execution) and recovery after failed Parse/Sync.
- `postgres.sql` float8 semantics: decimal and hexadecimal input with
  round-to-nearest-even, `NaN(payload)` sign/significand bits, `Infinity`,
  finite arithmetic overflow/underflow as `22003`, NaN/Infinity/signed-zero
  propagation in arithmetic and `SUM`/`AVG`, numeric/float8 promotion and
  comparisons, numeric-to-float8 coercion, and checkpoint/array serialization
  that preserves NaN payload bits and signed zero.
- `postgres.sql` extended parameter inference: unknown standalone parameters
  default to text while casts, arithmetic, comparisons, target columns,
  `VALUES` columns across rows, `ON CONFLICT`, derived tables, views, CTEs
  (including pending transaction catalogs), `LIMIT`/`OFFSET`/`FETCH`
  arguments, and `RETURNING`/`WHERE` contexts infer and validate parameter
  types (`42P08`/`42P18`/`42P02`/`54023`).
- `postgres.protocol` prepared utilities: SQL `PREPARE ... AS`,
  `EXECUTE ... [(args)]`, and `DEALLOCATE [ALL]` share the connection-local
  prepared namespace with protocol Parse/Bind, support nested `EXECUTE` with
  parameter substitution/coercion and a recursion limit, revalidate cached
  result metadata (`0A000`), preserve statements across failed `EXECUTE`, keep
  the unnamed statement on `DEALLOCATE ALL`, and replay through WAL.
- `postgres.sql` system catalogs and psql compatibility: read-only virtual
  `pg_catalog` relations (`pg_namespace`, `pg_class`, `pg_attribute`,
  `pg_type`, `pg_index`, `pg_constraint`, `pg_attrdef`, `pg_database`,
  `pg_roles`/`pg_user`, `pg_settings`, `pg_tablespace`, `pg_am`, `pg_proc`,
  `pg_operator`, `pg_cast`, `pg_description`, `pg_depend`, `pg_publication`,
  `pg_publication_tables`, `pg_replication_slots`, `pg_stat_activity`,
  `pg_locks`, `pg_inherits`, `pg_enum`, `pg_extension`, `pg_sequence`,
  `pg_sequences`, `pg_matviews`, `pg_indexes`) and
  `information_schema` views (`tables`, `columns`, `views`, `schemata`,
  `table_constraints`, `key_column_usage`, `referential_constraints`,
  `check_constraints`, `routines`, `sequences`, `triggers`, `domains`)
  materialized from live `Database` metadata at query time with schema-aware
  `pg_namespace`/`pg_class`/`pg_attribute`/constraint rows, sequence and
  materialized-view metadata, and `pg_indexes` (transactional
  with catalog snapshots, read-only with `42501` on writes, never stored in
  `Database.tables`, WAL, or checkpoints), schema-qualified
  `pg_catalog`/`information_schema` access plus implicit `pg_catalog`
  search-path resolution, built-in functions (`current_database`,
  `current_schema`, `current_schemas`, `version`, `pg_backend_pid`,
  `current_user`/`session_user`/`user`, `pg_get_userbyid`,
  `pg_table_is_visible`, `pg_type_is_visible`, `format_type`, `pg_get_expr`,
  `pg_get_viewdef`, `pg_get_indexdef`, `pg_get_constraintdef`,
  `pg_get_function_arguments`/`result`, `obj_description`, `col_description`,
  `shobj_description`, `has_table_privilege`, `has_database_privilege`,
  `pg_has_role`, `pg_size_pretty`, `pg_database_size`, `pg_tablespace_location`,
  `pg_tablespace_size`, `pg_encoding_to_char`, `current_setting`, and relation
  size helpers), and psql catalog query compatibility for `\dt`,
  `\d <table>`, `\dv`, `\di`, `\dn`, `\du`, and `\l`.
- `postgres.protocol` session: startup handshake with the PostgreSQL
  `ParameterStatus` set, simple-query responses, and extended-query
  `Parse`/`Bind`/`Describe`/`Execute`/`Close`/`Sync`/`Flush` with text and
  binary parameters, named and unnamed portal suspension, Bind/Describe
  format-count and deferred result-format validation, portal lifetime across
  errors in explicit transactions, and extended-protocol `COPY` streaming
  (text, CSV, and binary) without premature `ReadyForQuery`. Blocking row,
  table, and advisory lock waits in both simple and extended protocol release
  the engine mutex, sleep, and retry; extended `Execute` retries preserve
  bound portal parameters and `Parse`/`Bind`/`Execute`/`Sync` pipeline state,
  and deadlocks surface `40P01` with the proper failed-transaction or idle
  `ReadyForQuery` status. Stray `CopyData`/`CopyDone`/`CopyFail` messages
  outside COPY mode are ignored, and simple `Query` drops the unnamed
  statement and portal like PostgreSQL.
- `postgres.sql` MVCC: row versions with `xmin`/`xmax` and stable row IDs,
  transaction status, per-statement snapshots, read-committed visibility,
  aborted-version hiding, write-write conflict detection (`40001`), and
  `VACUUM` dead-version reclamation. Row-level locking supports `FOR UPDATE`,
  `FOR NO KEY UPDATE`, `FOR SHARE`, and `FOR KEY SHARE` with `NOWAIT`,
  `SKIP LOCKED`, `OF` table/alias lists, lock upgrades, transaction-end
  release, wait-for deadlock detection (`40P01`), and `LOCK TABLE` modes.
  Locking clauses work over inner and outer joins (rejecting nullable outer-join
  sides with `0A000`), push through simple derived tables and CTEs, and reject
  `DISTINCT`, `GROUP BY`, aggregates, window functions, set operations, WITH
  query `OF` targets, and invalid `OF` references with PostgreSQL SQLSTATEs.
  Isolation levels support `READ COMMITTED`, fixed-snapshot `REPEATABLE READ`,
  and `SERIALIZABLE` with exact row-read and predicate/range tracking plus
  conservative table fallback, detecting read/write dependency cycles across
  joins, subqueries, aggregates, and `INSERT ... SELECT` with retryable
  `40001`. Transaction control accepts `BEGIN [ISOLATION LEVEL ...] [READ
  ONLY|READ WRITE]`, `SET TRANSACTION ...`, `SET [SESSION CHARACTERISTICS AS]
  TRANSACTION ...`, `SET default_transaction_isolation`/
  `default_transaction_read_only`, and `SHOW transaction_isolation`,
  `transaction_read_only`, and default variants, enforcing read-only
  transactions with `25006`. Savepoints (`SAVEPOINT`, `ROLLBACK TO`,
  `RELEASE`) restore row and staged-catalog state, release row locks acquired
  after the savepoint, and recover aborted transactions. Two-phase
  transactions (`PREPARE TRANSACTION`, `COMMIT PREPARED`, `ROLLBACK
  PREPARED`) retain row, table, and transaction advisory locks across sessions
  until resolved. Session and transaction advisory locks (`pg_advisory_lock*`,
  `pg_try_advisory_lock*`, `pg_advisory_unlock*`) are available as well.
- `postgres.sql` storage: append-only checksummed WAL with stable fsyncs
  (or `BLOOD_PG_SYNC=ordered` for ordered-write syncing),
  startup replay, torn/corrupt tail truncation, committed-only transaction
  logging, parameter serialization, logical message WAL records skipped during
  data replay, and `CHECKPOINT` snapshots with a base LSN and WAL compaction
  that retains WAL needed by active replication slots until they advance.
  Checkpoints and WAL replay cover schemas, sequence definitions and current
  sequence state (including non-transactional `nextval`/`setval` updates),
  materialized-view definitions and exact rows, and schema-qualified views;
  temporary tables and temporary sequences are session-local and excluded
  from WAL and checkpoints.
- `postgres.roles`: roles and privileges with `CREATE`/`ALTER`/`DROP`
  ROLE/USER/GROUP, password/valid-until attributes, `GRANT`/`REVOKE` role
  membership with `ADMIN`/`INHERIT`/`SET` options, `GRANT`/`REVOKE` object
  privileges with grant options and `CASCADE`/`RESTRICT`, `SET ROLE`,
  `SET SESSION AUTHORIZATION`, `RESET ROLE`, `pg_roles`/`pg_user`/
  `pg_auth_members`/`pg_shadow`/`pg_policy`/`pg_policies` and ACL catalogs,
  `has_*_privilege`/`pg_has_role`/`row_security_active` functions, and
  row-level security policies (`CREATE`/`ALTER`/`DROP POLICY`, permissive and
  restrictive `USING`/`WITH CHECK` expressions for SELECT/INSERT/UPDATE/DELETE,
  `ENABLE`/`FORCE ROW LEVEL SECURITY`, `BYPASSRLS`, superuser/owner
  enforcement, and `row_security` GUC behavior) enforced across DML, queries,
  views, COPY, MERGE, savepoints, WAL, and checkpoints.
- `postgres.explain`/`planner`/`guc`/`maintenance`: `EXPLAIN [ANALYZE]
  [VERBOSE] [COSTS] [BUFFERS] [SETTINGS] [FORMAT TEXT|JSON|XML|YAML]` for
  SELECT/INSERT/UPDATE/DELETE/MERGE/EXECUTE with plan nodes, estimated/actual
  rows, loops, timing, and serialization; table/column statistics collected by
  `ANALYZE`, planner cost/cardinality estimation, `VACUUM`, `REINDEX`,
  `CLUSTER`, `DISCARD`, and session/transaction GUC handling with
  `SET`/`SET LOCAL`/`RESET`/`RESET ALL`/`SHOW`/`SHOW ALL`,
  `current_setting`/`set_config`/`pg_settings`, `DateStyle`, `IntervalStyle`,
  `TimeZone`, `search_path`, and common server parameters.
- `postgres.cursors`/`twophase`/`notify`: SQL cursors (`DECLARE [BINARY]
  [INSENSITIVE|ASENSITIVE] [SCROLL|NO SCROLL] CURSOR ... FOR`, `FETCH
  FIRST/NEXT/PRIOR/LAST/ABSOLUTE/RELATIVE/ALL/FORWARD/BACKWARD`, `MOVE`,
  `CLOSE`, `WHERE CURRENT OF`, cursor lifetime across transactions/savepoints,
  wire-level `FETCH` command tags); two-phase transactions with
  `PREPARE TRANSACTION`, `COMMIT PREPARED`, `ROLLBACK PREPARED`,
  `max_prepared_transactions`, `pg_prepared_xacts`, WAL prepare/finish/abort
  records and checkpoint recovery; `LISTEN`/`NOTIFY`/`UNLISTEN`, `pg_notify`,
  `pg_listening_channels`, `pg_notification_queue_usage`, transactional
  notification delivery, and per-session notification queues in the server.
- `postgres.jsonpath`/`sqljson`/`regex`/`catalog_extras`: advanced JSONPath
  arithmetic and `.keyvalue()` object identity semantics, typed JSONPath
  comparisons, `JSON_TABLE` row/column projection with nested paths and
  `FOR ORDINALITY`/`EXISTS`/error columns, SQL/JSON `JSON_VALUE`/`JSON_QUERY`/
  `JSON_EXISTS`/`JSON_OBJECT`/`JSON_ARRAY`/`JSON_SERIALIZE` and JSONPath
  methods, additional scalar/date/string/regex functions
  (`regexp_instr`/`regexp_replace` options, `regexp_count`, `regexp_substr`,
  `regexp_like`, `format`, date/time helpers), and extended psql catalog
  compatibility (`pg_stats`/statistics/comments/policy/catalog queries).
- `postgres.user_types`/data types: bit and varbit strings with bitwise and
  shift operators and casts; `inet`, `cidr`, `macaddr`, and `macaddr8`
  network types with address arithmetic/comparison/containment operators and
  helpers; `money`, `uuid`, `timestamptz`/`timetz` with timezone-aware I/O
  and binary results; domains (defaults, NOT NULL, CHECK constraints,
  `ALTER DOMAIN`), enums (`CREATE TYPE ... AS ENUM`, ordering, labels),
  composite types, range types, user-defined types/type DDL, `CREATE CAST`
  and user-defined operators/operator classes, with catalog metadata
  (`pg_type`, `pg_enum`, `pg_cast`, `pg_operator`, `pg_opclass`), array
  integration, binary/COPY/protocol encoding, and WAL/checkpoint persistence.
- `postgres.partition`/`tablesample`: table inheritance (`INHERITS`, `ONLY`,
  parent/child row visibility, DML routing, `tableoid`, `pg_inherits`) and
  declarative partitioning (`PARTITION BY RANGE/LIST/HASH`, `PARTITION OF`,
  `FOR VALUES ...`, `DEFAULT` partitions, partition pruning, tuple routing for
  INSERT/UPDATE/DELETE/MERGE/COPY, `ATTACH`/`DETACH PARTITION`,
  `pg_partitioned_table`/`pg_inherits`/`relispartition`/`relpartbound`
  catalog metadata, constraints/indexes, RLS/triggers/rollback and WAL/checkpoint
  persistence); `TABLESAMPLE SYSTEM`/`BERNOULLI` with optional `REPEATABLE`
  seeds in FROM with aliases and joins.
- `postgres.fts`: full-text search with `tsvector`/`tsquery` types, literals
  and casts, weighted positions, matching/containment/concatenation/phrase
  operators, `to_tsvector`/`to_tsquery`/`plainto_tsquery`/`phraseto_tsquery`/
  `websearch_to_tsquery`, `setweight`/`strip`/`numnode`/`querytree`/`ts_rank`/
  `ts_rank_cd`/`ts_headline`, `json/jsonb_to_tsvector`, `tsvector_to_array`/
  `array_to_tsvector`, text search parsers/templates/dictionaries/
  configurations DDL and catalogs (`pg_ts_*`), built-in `simple`/`english`
  configs and stemming/stopwords, `ts_debug`/`ts_parse`/`ts_token_type`,
  GIN/GiST declarations, and WAL/checkpoint persistence.
- `postgres.extensions`/`foreign`/`languages`: `CREATE/DROP/ALTER EXTENSION`
  with `pg_extension`/`pg_available_extensions`/`pg_available_extension_versions`
  catalogs and built-in contrib-style extensions (`uuid-ossp`, `pgcrypto`
  subset, `hstore` operators/casts, `citext`, `unaccent`, `btree_gin`/
  `btree_gist`, `tablefunc`, `plpgsql`); SQL/MED DDL and catalogs for foreign
  data wrappers, servers, user mappings, and foreign tables including
  `file_fdw` CSV/text reads and `postgres_fdw`-style loopback; procedural
  language DDL/catalogs (`pg_language`), trusted/untrusted enforcement, `DO`,
  and language resolution; WAL/checkpoint persistence.
- `postgres.collation`/`encoding`/`aggregate_ddl`: `CREATE/DROP/ALTER
  COLLATION`, `pg_collation`, `COLLATE` expressions/columns, collation-aware
  comparisons/ordering/grouping, encoding/conversion DDL and catalogs
  (`pg_conversion`, `convert`/`convert_from`/`convert_to`, `encode`/`decode`,
  `pg_client_encoding`, `pg_encoding_to_char`/`pg_char_to_encoding`), expanded
  GUC handling (`SHOW ALL`, `SET LOCAL`, `RESET ALL`, `current_setting`/
  `set_config`, `pg_settings`, DateStyle/IntervalStyle/TimeZone and common
  parameters), and `CREATE/DROP/ALTER AGGREGATE` plus built-in aggregates
  (`bool_and/or`, `every`, bit aggregates, `string_agg`, JSON/array aggregates,
  statistical aggregates, ordered-set aggregates) with catalog metadata and
  WAL/checkpoint persistence.
- `postgres.geometry`/`multirange`/`xml_funcs`: geometric types (`point`,
  `line`, `lseg`, `box`, `path`, `polygon`, `circle`) with textual I/O,
  constructors/casts, distance/containment/overlap/intersection/bounding-box
  operators and helper functions; range types (`int4range`, `int8range`,
  `numrange`, `tsrange`, `tstzrange`, `daterange`, `CREATE TYPE ... AS RANGE`)
  and multirange types with canonicalization, bounds, constructors, range
  algebra/operators and `range_merge`; XML type metadata plus `xmlparse`,
  `xmlserialize`, `xmlelement`, `xmlforest`, `xmlconcat`, and `xmlagg`
  support, integrated with arrays, casts, binary protocol, catalogs, and
  WAL/checkpoint persistence.
- `postgres.rules`/`views`/`comments`: automatically updatable views with
  column lists, defaults, `RETURNING`, `WITH [LOCAL|CASCADED] CHECK OPTION`,
  `security_barrier`/`security_invoker`, `CREATE OR REPLACE VIEW`,
  `ALTER VIEW`, and INSTEAD OF triggers; rule DDL and expansion
  (`CREATE/DROP/ALTER RULE`, `pg_rewrite`/`pg_rules`, `_RETURN` view rules,
  `DO INSTEAD`/`DO ALSO`, `NEW`/`OLD`, `RETURNING`, recursion guard);
  `COMMENT ON` for tables/columns/views/indexes/schemas/databases/roles/
  functions/procedures/triggers/constraints/sequences/types/domains/
  extensions/policies with `pg_description` and `obj_description`/
  `col_description`/`shobj_description`; and remaining DDL parity
  (`ALTER TABLE` column defaults/not-null/rename/add/drop, generated/identity,
  trigger/rule/RLS enable/disable, CTAS `WITH NO DATA`, `LIKE` options,
  `CREATE TABLE ... OF type`, `ALTER TYPE`/`ALTER DOMAIN` and `DROP DOMAIN`).
- `postgres.planner` advanced execution: additional SQL semantics and
  execution improvements across LATERAL/correlated subqueries, row
  constructors/comparisons, recursive CTEs, join/set/order/fetch semantics,
  window frames/named windows/filter clauses, grouping/HAVING/order edge
  cases, DML RETURNING with CTEs/joins, index/predicate pushdown, hash
  aggregation/join and sort improvements, prepared-statement parameter
  planning/plan cache behavior, and EXPLAIN plan-shape parity.
- `postgresd`: TCP listener serving both simple and extended protocol for real
  `psql`/libpq clients. Each connection runs on its own OS thread with a
  per-session transaction handle. Shared `PersistentDb` writes and transaction
  statements are serialized by the engine mutex, while autocommit read-only
  simple `SELECT`s execute concurrently against per-connection snapshots
  refreshed from a version counter. Simple-query and extended-protocol
  row/table/advisory lock waits release the engine mutex, sleep, and retry,
  allowing blocking locks and deadlock resolution across sessions without
  holding the engine mutex indefinitely. Data is stored in `BLOOD_PG_DATA` (default
  `blood-pgdata`) as `wal.log`. Setting `BLOOD_PG_PASSWORD` enables
  `SCRAM-SHA-256` authentication by default; `BLOOD_PG_AUTH=md5` selects MD5
  challenge-response authentication and `BLOOD_PG_AUTH=password` selects
  `AuthenticationCleartextPassword` instead; password, MD5, and SCRAM proof
  checks are constant-time, SCRAM validates the GS2 header and channel-binding
  attribute, and authentication/protocol failures report `FATAL` errors with
  PostgreSQL SQLSTATEs and messages. Startup accepts protocol 3.0–3.2, rejects
  missing users and invalid `replication` values, reports the full PostgreSQL
  `ParameterStatus` set (including `application_name` and
  `session_authorization`), and sends `FATAL` errors for unsupported protocol
  versions, malformed startup layouts, unknown message types, and rejected
  extended/fast-path messages in replication mode. Setting `BLOOD_PG_SSL_CERT`
  and `BLOOD_PG_SSL_KEY` to PEM files enables `SSLRequest` → `'S'` upgrade over
  Blood's TLS 1.3 implementation.

This is not yet 1:1 PostgreSQL parity. SERIALIZABLE conflict detection uses
conservative table-level fallback for some joined/aggregated or derived
sources rather than full index/predicate-lock granularity and a complete
rw-antidependency graph, and writes and transactions still share one engine
mutex. Locking clauses over derived tables push into the underlying subquery,
so outer filters may lock more inner rows than PostgreSQL would. Remaining SQL
surface includes advanced PL/pgSQL features (cursors, `FOR ... IN` query loops,
record types, `GET DIAGNOSTICS`, nested `DECLARE`, dynamic `EXECUTE`),
polymorphic/variadic/`OUT`-argument functions and type-based overload
resolution, SQL-function DML side effects when called from expression context,
trigger dependency cascades, virtual generated columns, exclusion operators
beyond equality, and full psql `\d+`/publication/policy catalog rendering.
Within the schema/sequence/materialized-view/temporary-table and user-type
slices, remaining gaps include schema ownership/`AUTHORIZATION` validation and
dependency tracking for `DROP SCHEMA ... CASCADE`, schema-qualified
user-defined function/type resolution (types are effectively public even when
created under a non-public `search_path`), `ALTER TYPE ... CASCADE` propagation
to typed tables, `regclass` OID casts/output for `pg_sequence.seqrelid`-style
queries, `OWNED BY` dependency enforcement, materialized-view `CONCURRENTLY`
unique-index checks and dependent-object tracking, temporary views, and
PostgreSQL-compatible `pg_temp_*` backend numbering. Partitioning/inheritance
and TABLESAMPLE cover the common RANGE/LIST/HASH, `ONLY`, `tableoid`, DML
routing, `ATTACH`/`DETACH`, and `SYSTEM`/`BERNOULLI` paths but not every
PostgreSQL pruning/cross-partition update/foreign-partition combination.
Full-text search implements the core `tsvector`/`tsquery`, catalog, ranking,
headline, and dictionary/configuration surface with built-in `simple`/`english`
configs rather than every language/stemmer. Extension/FDW coverage is a native
subset (`uuid-ossp`, `pgcrypto` subset, `hstore`/`citext` partial semantics,
`file_fdw` and loopback foreign tables; custom FDW/language handlers and all
contrib extensions are not executed), and geometry/multirange/XML support
covers the common types, operators, functions, casts, and catalogs rather than
every edge case.
Remaining pgoutput gaps: two-phase/prepared transaction decoding
(`PREPARE TRANSACTION`/`COMMIT PREPARED`/`ROLLBACK PREPARED` and the
`BeginPrepare`/`Prepare`/`CommitPrepared`/`RollbackPrepared`/`StreamPrepare`
messages) remains incomplete in pgoutput even though prepared transactions now
write WAL prepare/finish records and survive checkpoint recovery; the
`two_phase` option is validated for protocol 3+ only.
Origin filtering (`origin none`/`any`) is parsed and validated, but the engine
has no replication-origin catalog or origin-tagged WAL, so every change is
treated as local origin and both settings produce the same output. Only the
built-in `pgoutput` and `test_decoding` output plugins are available;
dynamically loaded shared-library logical decoding plugins cannot be supported
by Blood (no plugin ABI/FFI loader). In-progress streaming is bounded by the
commit-buffered WAL: `StreamStart`/changes/`StreamStop`/`StreamCommit` or
`StreamAbort` are emitted when a transaction resolves at its commit or abort
record rather than as mid-transaction chunks, and aborted transaction records
are only retained in WAL while a logical replication slot exists. The SQL
engine supports CTE-wrapped `INSERT` but not `WITH ... UPDATE`/`DELETE`, so
CTE decoding covers the statements the engine executes; cascaded side effects
are emitted in table order rather than exact statement interleaving.
`REPLICA IDENTITY NOTHING` and tables without a replica identity suppress
UPDATE/DELETE changes instead of raising the publisher-side error, and
`REPLICA IDENTITY USING INDEX` supports unique single-column and composite
unique constraints (not partial/expression indexes; virtual generated columns
are unsupported). Publication action lists (`publish = ...`),
`TABLES IN SCHEMA`, partitions/`publish_via_partition_root`, and row-filter
validation against the replica identity are not implemented. The SQL
`pg_logical_emit_message` return value is formatted LSN text (not a `pg_lsn`
typed column) and its `flush` argument is accepted but ignored. PostgreSQL
physical WAL-format compatibility (this engine uses a custom checksummed
SQL-record log and checkpoint snapshots, not PostgreSQL WAL
segments/timelines/CRCs) and broader performance benchmarking against the C
server are still pending.

Wire/auth gaps blocked on Blood's std TLS package (0.0.26): TLS 1.2 and
certificate-based (`pg_hba` `cert`) client-certificate authentication cannot be
implemented yet because `std.tls` implements TLS 1.3 only (`HS_TLS13 = 0x0304`
in `handshake.blood`; a TLS 1.2 ClientHello is rejected with a
`protocol_version` alert) and `tls.ServerConfig` exposes only identities,
fallback, ALPN, suites, and groups — no client-certificate request or trust
anchor configuration. `SCRAM-SHA-256-PLUS` channel binding is likewise not
advertised because the TLS session does not expose the server-certificate hash
needed for `tls-server-end-point` binding. `CancelRequest` packets are accepted
but do not yet interrupt a running query, and the legacy fast-path
`FunctionCall` message returns an unsupported-feature error.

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

The psql catalog compatibility test runs against the Blood server and, when
the C oracle paths are set, compares outputs with C PostgreSQL:

```sh
BLOOD_DIFF_BLOOD_BIN=/tmp/postgresd \
BLOOD_DIFF_PSQL=/path/to/psql \
BLOOD_DIFF_INITDB=/path/to/initdb \
BLOOD_DIFF_PG_CTL=/path/to/pg_ctl \
python3 bench/test_psql_catalog.py
```

The wire-level suites (authentication, TLS, COPY binary, MVCC/locking,
replication, query tails, derived parameters, prepared utilities) and the full
differential corpus run with the same environment variables:

```sh
cd bench
BLOOD_DIFF_BLOOD_BIN=/tmp/postgresd \
BLOOD_DIFF_PSQL=/path/to/psql \
BLOOD_DIFF_INITDB=/path/to/initdb \
BLOOD_DIFF_PG_CTL=/path/to/pg_ctl \
python3 -m unittest discover -p 'test_*.py'
cd ..
python3 bench/differential.py --blood-bin /tmp/postgresd \
  --psql /path/to/psql --initdb /path/to/initdb --pg-ctl /path/to/pg_ctl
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
