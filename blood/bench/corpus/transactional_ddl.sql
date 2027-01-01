CREATE TABLE diff_catalog (id integer PRIMARY KEY, name text);
INSERT INTO diff_catalog VALUES (1, 'before');
BEGIN;
ALTER TABLE diff_catalog ADD COLUMN active boolean DEFAULT true;
UPDATE diff_catalog SET name = 'draft' WHERE id = 1;
CREATE VIEW diff_pending AS SELECT id, name, active FROM diff_catalog;
SELECT * FROM diff_pending;
CREATE TABLE diff_scratch (n integer, label text);
COPY diff_scratch FROM STDIN WITH (FORMAT csv);
1,temporary
2,second
\.
SELECT n, label FROM diff_scratch ORDER BY n;
ROLLBACK;
SELECT * FROM diff_catalog;
CREATE TABLE diff_scratch (id integer);
BEGIN;
DROP TABLE diff_catalog;
ROLLBACK;
SELECT * FROM diff_catalog;
BEGIN;
INSERT INTO diff_catalog VALUES (2, 'kept');
ALTER TABLE diff_catalog ADD COLUMN active boolean DEFAULT false;
CREATE VIEW diff_pending AS SELECT id, name, active FROM diff_catalog;
CREATE INDEX diff_catalog_name ON diff_catalog (name);
UPDATE diff_catalog SET active = true WHERE id = 2;
COMMIT;
SELECT * FROM diff_pending ORDER BY id;
BEGIN;
DROP VIEW diff_pending;
DROP INDEX diff_catalog_name;
ROLLBACK;
SELECT * FROM diff_pending ORDER BY id;
