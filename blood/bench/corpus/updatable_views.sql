DROP SCHEMA IF EXISTS diff_uv CASCADE;
CREATE SCHEMA diff_uv;
SET search_path TO diff_uv, public;
CREATE TABLE uv_base (id integer PRIMARY KEY, v integer DEFAULT 42, name text);
CREATE VIEW uv_v1 AS SELECT id, v FROM uv_base WHERE v > 0;
INSERT INTO uv_v1 (id) VALUES (1);
INSERT INTO uv_v1 (id, v) VALUES (2, -5);
SELECT id, v, name FROM uv_base ORDER BY id;
UPDATE uv_v1 SET v = -7 WHERE id = 1;
DELETE FROM uv_v1 WHERE id = 2;
SELECT id, v, name FROM uv_base ORDER BY id;
INSERT INTO uv_v1 VALUES (3, 10) RETURNING id, v, v * 2 AS doubled;
UPDATE uv_v1 SET v = 11 WHERE id = 3 RETURNING *;
DELETE FROM uv_v1 WHERE id = 3 RETURNING id;
SELECT id, v FROM uv_base ORDER BY id;

CREATE VIEW uv_alias(a, b) AS SELECT id, v FROM uv_base WHERE v > 0;
INSERT INTO uv_alias (a) VALUES (4);
INSERT INTO uv_alias (a, b) VALUES (5, 50);
UPDATE uv_alias SET b = b + 1 WHERE a = 5;
DELETE FROM uv_alias WHERE a = 4;
SELECT id, v FROM uv_base ORDER BY id;

CREATE VIEW uv_nested AS SELECT a, b FROM uv_alias WHERE a > 10;
INSERT INTO uv_nested VALUES (11, 110);
INSERT INTO uv_nested VALUES (12, 120);
UPDATE uv_nested SET b = 111 WHERE a = 11;
DELETE FROM uv_nested WHERE a = 12;
SELECT id, v FROM uv_base ORDER BY id;

CREATE VIEW uv_expr AS SELECT id, v, v + 1 AS vp FROM uv_base;
INSERT INTO uv_expr (id, v) VALUES (20, 5);
SELECT id, v, vp FROM uv_expr WHERE id = 20;
UPDATE uv_expr SET v = 6 WHERE id = 20;
SELECT id, v, vp FROM uv_expr WHERE id = 20;
DELETE FROM uv_expr WHERE id = 20;
SELECT id, v FROM uv_base ORDER BY id;

CREATE VIEW uv_chk AS SELECT id, v FROM uv_base WHERE v > 0 WITH CHECK OPTION;
INSERT INTO uv_chk VALUES (30, 1);
UPDATE uv_chk SET v = 2 WHERE id = 30;
DELETE FROM uv_chk WHERE id = 30;
SELECT count(*) FROM uv_base WHERE id = 30;

CREATE VIEW uv_loc AS SELECT id, v FROM uv_base WHERE v > 0 WITH LOCAL CHECK OPTION;
CREATE VIEW uv_cas AS SELECT id, v FROM uv_loc WHERE id > 0 WITH CASCADED CHECK OPTION;
INSERT INTO uv_cas VALUES (31, 5);
SELECT id, v FROM uv_base WHERE id = 31;
DELETE FROM uv_cas WHERE id = 31;

CREATE VIEW uv_default AS SELECT id, v FROM uv_base;
ALTER VIEW uv_default ALTER COLUMN v SET DEFAULT 77;
INSERT INTO uv_default (id) VALUES (40);
SELECT id, v FROM uv_base WHERE id = 40;
ALTER VIEW uv_default ALTER COLUMN v DROP DEFAULT;
INSERT INTO uv_default (id) VALUES (41);
SELECT id, v FROM uv_base WHERE id = 41;
ALTER VIEW uv_default RENAME COLUMN v TO val;
SELECT id, val FROM uv_default WHERE id = 41;
ALTER VIEW uv_default RENAME TO uv_default2;
SELECT count(*) FROM pg_class WHERE relname IN ('uv_default', 'uv_default2');
CREATE OR REPLACE VIEW uv_default2 AS SELECT id, val, name FROM (SELECT id, v AS val, name FROM uv_base) AS s WHERE id < 100;
SELECT id, val, name FROM uv_default2 WHERE id = 41;

CREATE VIEW uv_opts WITH (security_barrier = true, security_invoker = true) AS SELECT id, v FROM uv_base;
SELECT reloptions FROM pg_class WHERE relname = 'uv_opts';
ALTER VIEW uv_opts SET (security_invoker = false);
SELECT reloptions FROM pg_class WHERE relname = 'uv_opts';
ALTER VIEW uv_opts RESET (security_invoker);
SELECT reloptions FROM pg_class WHERE relname = 'uv_opts';
ALTER VIEW uv_opts SET (security_barrier = false);
SELECT reloptions FROM pg_class WHERE relname = 'uv_opts';

CREATE VIEW uv_with AS SELECT id, v FROM uv_base WHERE v > 0 WITH LOCAL CHECK OPTION;
SELECT reloptions FROM pg_class WHERE relname = 'uv_with';
INSERT INTO uv_with VALUES (50, 5);
SELECT id, v FROM uv_base WHERE id = 50;
DELETE FROM uv_with WHERE id = 50;

CREATE OR REPLACE VIEW uv_replace AS SELECT id, v FROM uv_base;
CREATE OR REPLACE VIEW uv_replace AS SELECT id, v, name FROM uv_base;
SELECT count(*) FROM pg_class WHERE relname = 'uv_replace';
INSERT INTO uv_replace VALUES (60, 6, 'x');
SELECT id, v, name FROM uv_base WHERE id = 60;
DELETE FROM uv_replace WHERE id = 60;

SET search_path TO public;
DROP SCHEMA diff_uv CASCADE;
