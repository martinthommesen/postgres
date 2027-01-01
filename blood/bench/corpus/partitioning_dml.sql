CREATE TABLE p4 (a int, b text) PARTITION BY RANGE (a);
CREATE TABLE p4a PARTITION OF p4 FOR VALUES FROM (1) TO (10);
CREATE TABLE p4b PARTITION OF p4 FOR VALUES FROM (10) TO (20);
INSERT INTO p4 VALUES (1,'x'),(2,'y'),(11,'z');
UPDATE p4 SET a = a + 10 WHERE a = 1;
SELECT tableoid::regclass, a, b FROM p4 ORDER BY a, b;
UPDATE p4 SET a = 5 WHERE a = 11;
SELECT tableoid::regclass, a, b FROM p4 ORDER BY a, b;
COPY p4 (a, b) FROM STDIN;
3	three
12	twelve
\.
SELECT tableoid::regclass, a, b FROM p4 ORDER BY a, b;
CREATE TABLE src (a int, b text);
INSERT INTO src VALUES (4,'four'),(13,'thirteen'),(2,'update-y');
MERGE INTO p4 USING src ON p4.a = src.a
WHEN MATCHED THEN UPDATE SET b = src.b
WHEN NOT MATCHED THEN INSERT (a, b) VALUES (src.a, src.b);
SELECT tableoid::regclass, a, b FROM p4 ORDER BY a, b;
DELETE FROM p4 WHERE a >= 10;
SELECT tableoid::regclass, a, b FROM p4 ORDER BY a, b;
TRUNCATE p4;
SELECT count(*) FROM p4;
SELECT count(*) FROM p4a;
SELECT count(*) FROM p4b;
CREATE TABLE pa (a int, b text) PARTITION BY RANGE (a);
CREATE TABLE pa1 PARTITION OF pa FOR VALUES FROM (1) TO (10);
CREATE TABLE pa_extra (a int, b text);
INSERT INTO pa_extra VALUES (15, 'fifteen');
ALTER TABLE pa ATTACH PARTITION pa_extra FOR VALUES FROM (10) TO (20);
SELECT tableoid::regclass, a, b FROM pa ORDER BY a;
INSERT INTO pa VALUES (15, 'fifteen2');
SELECT a, b FROM pa ORDER BY a, b;
ALTER TABLE pa DETACH PARTITION pa_extra;
SELECT a, b FROM pa ORDER BY a, b;
SELECT a, b FROM pa_extra ORDER BY a, b;
SELECT inhrelid::regclass, inhparent::regclass FROM pg_inherits WHERE inhparent = 'pa'::regclass ORDER BY 1;
CREATE TABLE ptlog(msg text);
CREATE FUNCTION ptf() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN INSERT INTO ptlog VALUES (TG_TABLE_NAME); RETURN NEW; END $$;
CREATE TABLE tpt (a int, b text) PARTITION BY RANGE (a);
CREATE TRIGGER tpt_trg AFTER INSERT OR UPDATE OR DELETE ON tpt FOR EACH ROW EXECUTE FUNCTION ptf();
CREATE TABLE tpt1 PARTITION OF tpt FOR VALUES FROM (1) TO (10);
INSERT INTO tpt VALUES (2, 'x');
UPDATE tpt SET b = 'y' WHERE a = 2;
DELETE FROM tpt WHERE a = 2;
SELECT msg FROM ptlog ORDER BY msg;
CREATE TABLE pad (a int, b text) PARTITION BY RANGE (a);
CREATE TABLE pad1 PARTITION OF pad FOR VALUES FROM (1) TO (10);
INSERT INTO pad VALUES (3, 'three');
ALTER TABLE pad ADD COLUMN z int DEFAULT 9;
SELECT a, z FROM pad ORDER BY a;
SELECT a, z FROM pad1 ORDER BY a;
