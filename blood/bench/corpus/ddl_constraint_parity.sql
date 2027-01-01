CREATE TABLE diff_ddl_checks (id integer PRIMARY KEY, lo integer, hi integer, active boolean, CHECK (lo IS NULL OR hi IS NULL OR lo <= hi), CONSTRAINT diff_ddl_positive CHECK (lo > 0 OR hi > 0));
INSERT INTO diff_ddl_checks VALUES (1, 1, 2, true), (2, NULL, 5, true), (3, 5, NULL, false), (4, NULL, NULL, false);
SELECT id, lo, hi FROM diff_ddl_checks ORDER BY id;
UPDATE diff_ddl_checks SET lo = 2 WHERE id = 1;
SELECT id, lo, hi FROM diff_ddl_checks ORDER BY id;

CREATE TABLE diff_ddl_not_valid (a integer);
INSERT INTO diff_ddl_not_valid VALUES (-1);
ALTER TABLE diff_ddl_not_valid ADD CONSTRAINT diff_ddl_nv_pos CHECK (a > 0) NOT VALID;
ALTER TABLE diff_ddl_not_valid RENAME CONSTRAINT diff_ddl_nv_pos TO diff_ddl_nv_positive;
DELETE FROM diff_ddl_not_valid WHERE a = -1;
ALTER TABLE diff_ddl_not_valid VALIDATE CONSTRAINT diff_ddl_nv_positive;
INSERT INTO diff_ddl_not_valid VALUES (1);
ALTER TABLE diff_ddl_not_valid DROP CONSTRAINT IF EXISTS diff_ddl_nv_positive;
ALTER TABLE diff_ddl_not_valid DROP CONSTRAINT IF EXISTS diff_ddl_nv_positive;
INSERT INTO diff_ddl_not_valid VALUES (-2);
SELECT a FROM diff_ddl_not_valid ORDER BY a;

CREATE TABLE diff_ddl_partial (id integer, code text, active boolean);
CREATE UNIQUE INDEX diff_ddl_partial_idx ON diff_ddl_partial (id) WHERE active;
INSERT INTO diff_ddl_partial VALUES (1, 'a', true), (1, 'b', false), (2, 'c', true);
INSERT INTO diff_ddl_partial VALUES (1, 'd', true) ON CONFLICT (id) WHERE active DO UPDATE SET code = excluded.code RETURNING id, code, active;
INSERT INTO diff_ddl_partial VALUES (1, 'e', true) ON CONFLICT (id) WHERE active DO NOTHING RETURNING id, code;
INSERT INTO diff_ddl_partial VALUES (1, 'f', false) ON CONFLICT (id) WHERE active DO NOTHING RETURNING id, code, active;
SELECT id, code, active FROM diff_ddl_partial ORDER BY id, code;

CREATE TABLE diff_ddl_named (id integer, v text, CONSTRAINT diff_ddl_named_pk PRIMARY KEY (id));
INSERT INTO diff_ddl_named VALUES (1, 'one');
INSERT INTO diff_ddl_named VALUES (1, 'updated') ON CONFLICT ON CONSTRAINT diff_ddl_named_pk DO UPDATE SET v = excluded.v RETURNING id, v;
CREATE TABLE diff_ddl_named_pair (a integer, b integer, v text, CONSTRAINT diff_ddl_named_pair_ab UNIQUE (a, b));
INSERT INTO diff_ddl_named_pair VALUES (1, 2, 'x');
INSERT INTO diff_ddl_named_pair VALUES (1, 2, 'y') ON CONFLICT ON CONSTRAINT diff_ddl_named_pair_ab DO UPDATE SET v = excluded.v RETURNING a, b, v;

CREATE TABLE diff_ddl_excl (id integer, code text, active boolean, CONSTRAINT diff_ddl_excl_code EXCLUDE USING btree (code WITH =) WHERE (active));
INSERT INTO diff_ddl_excl VALUES (1, 'a', true), (2, 'a', false), (3, NULL, true), (4, NULL, true);
INSERT INTO diff_ddl_excl VALUES (5, 'a', true) ON CONFLICT DO NOTHING RETURNING id;
ALTER TABLE diff_ddl_excl RENAME CONSTRAINT diff_ddl_excl_code TO diff_ddl_excl_code2;
SELECT id, code, active FROM diff_ddl_excl ORDER BY id;
ALTER TABLE diff_ddl_excl DROP CONSTRAINT diff_ddl_excl_code2;
INSERT INTO diff_ddl_excl VALUES (5, 'a', true);
SELECT id, code, active FROM diff_ddl_excl ORDER BY id;

CREATE TABLE diff_ddl_pkey_default (id integer PRIMARY KEY, v text);
INSERT INTO diff_ddl_pkey_default VALUES (1, 'a');
INSERT INTO diff_ddl_pkey_default VALUES (1, 'b') ON CONFLICT ON CONSTRAINT diff_ddl_pkey_default_pkey DO UPDATE SET v = excluded.v RETURNING id, v;
CREATE TABLE diff_ddl_pkey_pair (a integer, b integer, v text, PRIMARY KEY (a, b));
INSERT INTO diff_ddl_pkey_pair VALUES (1, 2, 'x');
INSERT INTO diff_ddl_pkey_pair VALUES (1, 2, 'y') ON CONFLICT ON CONSTRAINT diff_ddl_pkey_pair_pkey DO UPDATE SET v = excluded.v RETURNING a, b, v;
