DROP SCHEMA IF EXISTS diff_ddl2 CASCADE;
CREATE SCHEMA diff_ddl2;
SET search_path TO diff_ddl2, public;

CREATE DOMAIN ddl_posint AS integer CHECK (VALUE > 0);
CREATE DOMAIN ddl_defd AS integer DEFAULT 7 NOT NULL;
CREATE TABLE ddl_dt (a ddl_posint, b ddl_defd);
INSERT INTO ddl_dt (a) VALUES (1);
INSERT INTO ddl_dt (a, b) VALUES (2, 3);
SELECT a, b FROM ddl_dt ORDER BY a;
ALTER DOMAIN ddl_posint ADD CONSTRAINT ddl_posint_lt CHECK (VALUE < 100);
ALTER DOMAIN ddl_posint DROP CONSTRAINT ddl_posint_lt;
ALTER DOMAIN ddl_posint SET DEFAULT 5;
INSERT INTO ddl_dt (b) VALUES (4);
SELECT a, b FROM ddl_dt ORDER BY a NULLS FIRST;
ALTER DOMAIN ddl_posint DROP DEFAULT;
ALTER DOMAIN ddl_posint SET NOT NULL;
ALTER DOMAIN ddl_posint DROP NOT NULL;
SELECT typname, typtype, typbasetype, typnotnull, typdefault FROM pg_type WHERE typname IN ('ddl_posint', 'ddl_defd') ORDER BY typname;
SELECT conname, contype, conrelid FROM pg_constraint WHERE contypid = (SELECT oid FROM pg_type WHERE typname = 'ddl_posint') ORDER BY conname;

CREATE TYPE ddl_pair AS (x integer, y text);
CREATE TABLE ddl_pt OF ddl_pair;
INSERT INTO ddl_pt VALUES (1, 'a');
SELECT x, y FROM ddl_pt;
SELECT relname, relkind FROM pg_class c JOIN pg_type t ON c.oid = t.typrelid WHERE t.typname = 'ddl_pair';

CREATE TYPE ddl_mood AS ENUM ('sad', 'ok', 'happy');
CREATE TABLE ddl_mt (m ddl_mood);
INSERT INTO ddl_mt VALUES ('ok');
SELECT m FROM ddl_mt;
SELECT typname, typtype FROM pg_type WHERE typname = 'ddl_mood';
SELECT enumlabel FROM pg_enum WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'ddl_mood') ORDER BY enumsortorder;

CREATE TABLE ddl_add (id integer);
INSERT INTO ddl_add VALUES (1), (2);
ALTER TABLE ddl_add ADD COLUMN ident integer GENERATED ALWAYS AS IDENTITY;
SELECT id, ident FROM ddl_add ORDER BY id;
CREATE TABLE ddl_addg (id integer);
INSERT INTO ddl_addg VALUES (1), (2);
ALTER TABLE ddl_addg ADD COLUMN doubled integer GENERATED ALWAYS AS (id * 10) STORED;
SELECT id, doubled FROM ddl_addg ORDER BY id;
CREATE TABLE ddl_addc (id integer);
INSERT INTO ddl_addc VALUES (1), (2);
ALTER TABLE ddl_addc ADD COLUMN z integer DEFAULT 5 CHECK (z > 0);
ALTER TABLE ddl_addc ADD COLUMN u integer UNIQUE;
SELECT id, z, u FROM ddl_addc ORDER BY id;

CREATE TABLE ddl_expr (a integer, b integer GENERATED ALWAYS AS (a * 2) STORED);
INSERT INTO ddl_expr (a) VALUES (3);
ALTER TABLE ddl_expr ALTER COLUMN b SET EXPRESSION AS (a * 3);
SELECT a, b FROM ddl_expr;
ALTER TABLE ddl_expr ALTER COLUMN b DROP EXPRESSION;
INSERT INTO ddl_expr (a, b) VALUES (4, 99);
SELECT a, b FROM ddl_expr ORDER BY a;

CREATE TABLE ddl_like_src (a integer NOT NULL DEFAULT 1 CHECK (a > 0), b text);
COMMENT ON TABLE ddl_like_src IS 'like table comment';
COMMENT ON COLUMN ddl_like_src.a IS 'like column comment';
CREATE TABLE ddl_like_dst (LIKE ddl_like_src INCLUDING ALL);
INSERT INTO ddl_like_dst (b) VALUES ('x');
SELECT a, b FROM ddl_like_dst;
SELECT obj_description(oid, 'pg_class'), col_description(oid, 1) FROM pg_class WHERE relname = 'ddl_like_dst';

CREATE TABLE ddl_trig (id integer);
CREATE FUNCTION ddl_trig_fn() RETURNS trigger LANGUAGE plpgsql AS $$BEGIN RETURN NEW; END;$$;
CREATE TRIGGER ddl_trig_t BEFORE INSERT ON ddl_trig FOR EACH ROW EXECUTE FUNCTION ddl_trig_fn();
SELECT tgenabled FROM pg_trigger WHERE tgname = 'ddl_trig_t';
ALTER TABLE ddl_trig DISABLE TRIGGER ddl_trig_t;
SELECT tgenabled FROM pg_trigger WHERE tgname = 'ddl_trig_t';
ALTER TABLE ddl_trig ENABLE TRIGGER ddl_trig_t;
SELECT tgenabled FROM pg_trigger WHERE tgname = 'ddl_trig_t';
CREATE RULE ddl_trig_rule AS ON DELETE TO ddl_trig DO INSTEAD NOTHING;
SELECT ev_enabled FROM pg_rewrite WHERE ev_class = (SELECT oid FROM pg_class WHERE relname = 'ddl_trig') AND rulename = 'ddl_trig_rule';
ALTER TABLE ddl_trig DISABLE RULE ddl_trig_rule;
SELECT ev_enabled FROM pg_rewrite WHERE ev_class = (SELECT oid FROM pg_class WHERE relname = 'ddl_trig') AND rulename = 'ddl_trig_rule';
ALTER TABLE ddl_trig ENABLE RULE ddl_trig_rule;
SELECT ev_enabled FROM pg_rewrite WHERE ev_class = (SELECT oid FROM pg_class WHERE relname = 'ddl_trig') AND rulename = 'ddl_trig_rule';

DROP TABLE ddl_dt;
DROP TABLE ddl_pt;
DROP TABLE ddl_mt;
DROP DOMAIN ddl_posint;
DROP DOMAIN ddl_defd;
DROP TYPE ddl_pair;
DROP TYPE ddl_mood;
SET search_path TO public;
DROP SCHEMA diff_ddl2 CASCADE;
