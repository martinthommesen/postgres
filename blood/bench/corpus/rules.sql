DROP SCHEMA IF EXISTS diff_rule CASCADE;
CREATE SCHEMA diff_rule;
SET search_path TO diff_rule, public;
CREATE TABLE ru_t (id integer, v integer);
CREATE TABLE ru_u (id integer, v integer);
CREATE TABLE ru_log (tag text, id integer, v integer);

CREATE RULE ru_ins AS ON INSERT TO ru_t DO INSTEAD INSERT INTO ru_u VALUES (NEW.id, NEW.v);
INSERT INTO ru_t VALUES (1, 10);
SELECT id, v FROM ru_u ORDER BY id;
SELECT count(*) FROM ru_t;

CREATE RULE ru_also AS ON INSERT TO ru_t WHERE NEW.v > 5 DO ALSO INSERT INTO ru_log VALUES ('ins', NEW.id, NEW.v);
INSERT INTO ru_t VALUES (2, 3);
INSERT INTO ru_t VALUES (3, 30);
SELECT tag, id, v FROM ru_log ORDER BY id;
SELECT id, v FROM ru_u ORDER BY id;
SELECT count(*) FROM ru_t;

DROP RULE ru_ins ON ru_t;
DROP RULE ru_also ON ru_t;

CREATE RULE ru_upd AS ON UPDATE TO ru_t WHERE OLD.id = 1 DO INSTEAD INSERT INTO ru_log VALUES ('upd', OLD.id, NEW.v);
INSERT INTO ru_t VALUES (1, 10), (2, 20);
UPDATE ru_t SET v = 99;
SELECT id, v FROM ru_t ORDER BY id;
SELECT tag, id, v FROM ru_log ORDER BY tag, id, v;

CREATE RULE ru_del AS ON DELETE TO ru_t WHERE OLD.id = 1 DO INSTEAD INSERT INTO ru_log VALUES ('del', OLD.id, OLD.v);
DELETE FROM ru_t;
SELECT id, v FROM ru_t ORDER BY id;
SELECT tag, id, v FROM ru_log ORDER BY tag, id, v;

DROP RULE ru_upd ON ru_t;
DROP RULE ru_del ON ru_t;

CREATE RULE ru_nothing AS ON DELETE TO ru_t DO INSTEAD NOTHING;
DELETE FROM ru_t;
SELECT count(*) FROM ru_t;
DROP RULE ru_nothing ON ru_t;

CREATE RULE ru_multi AS ON INSERT TO ru_t DO INSTEAD (INSERT INTO ru_u VALUES (NEW.id, NEW.v); INSERT INTO ru_log VALUES ('multi', NEW.id, NEW.v));
INSERT INTO ru_t VALUES (7, 70);
SELECT id, v FROM ru_u ORDER BY id;
SELECT tag, id, v FROM ru_log ORDER BY tag, id, v;
DROP RULE ru_multi ON ru_t;

CREATE TABLE ru_src (id integer, v integer);
CREATE RULE ru_src_ret AS ON INSERT TO ru_src DO INSTEAD INSERT INTO ru_u VALUES (NEW.id, NEW.v * 10) RETURNING id, v;
INSERT INTO ru_src VALUES (5, 6) RETURNING id;
INSERT INTO ru_src VALUES (6, 7) RETURNING *;
INSERT INTO ru_src VALUES (7, 8) RETURNING v;
DROP RULE ru_src_ret ON ru_src;

CREATE VIEW ru_v AS SELECT id, v FROM ru_t WHERE v > 0;
CREATE RULE ru_v_ins AS ON INSERT TO ru_v DO INSTEAD INSERT INTO ru_u VALUES (NEW.id, NEW.v);
INSERT INTO ru_v VALUES (9, 90);
SELECT id, v FROM ru_u WHERE id = 9;

ALTER RULE ru_v_ins ON ru_v RENAME TO ru_v_ins2;
SELECT rulename, ev_type, ev_enabled, is_instead FROM pg_rewrite WHERE ev_class = (SELECT oid FROM pg_class WHERE relname = 'ru_v') AND rulename <> '_RETURN' ORDER BY rulename;
DROP RULE ru_v_ins2 ON ru_v;

CREATE RULE ru_list AS ON INSERT TO ru_t DO INSTEAD INSERT INTO ru_u VALUES (NEW.id, NEW.v);
ALTER TABLE ru_t DISABLE RULE ru_list;
INSERT INTO ru_t VALUES (11, 110);
SELECT count(*) FROM ru_u WHERE id = 11;
SELECT count(*) FROM ru_t WHERE id = 11;
ALTER TABLE ru_t ENABLE RULE ru_list;
INSERT INTO ru_t VALUES (12, 120);
SELECT count(*) FROM ru_u WHERE id = 12;
DROP RULE ru_list ON ru_t;

SELECT tablename, rulename FROM pg_rules WHERE schemaname = 'diff_rule' ORDER BY tablename, rulename;

BEGIN;
CREATE RULE ru_tx AS ON DELETE TO ru_t DO INSTEAD NOTHING;
ROLLBACK;
SELECT count(*) FROM pg_rules WHERE schemaname = 'diff_rule' AND rulename = 'ru_tx';

SET search_path TO public;
DROP SCHEMA diff_rule CASCADE;
