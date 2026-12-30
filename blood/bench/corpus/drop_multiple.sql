CREATE TABLE diff_dm1 (id integer PRIMARY KEY, v integer);
CREATE TABLE diff_dm2 (id integer PRIMARY KEY, v integer);
CREATE TABLE diff_dm3 (id integer PRIMARY KEY, v integer);
CREATE INDEX diff_dm1_v_idx ON diff_dm1 (v);
CREATE INDEX diff_dm2_v_idx ON diff_dm2 (v);
DROP TABLE diff_dm1, diff_dm2;
SELECT count(*) FROM diff_dm3;
CREATE INDEX diff_dm3_v_idx ON diff_dm3 (v);
DROP INDEX diff_dm3_v_idx CASCADE;
