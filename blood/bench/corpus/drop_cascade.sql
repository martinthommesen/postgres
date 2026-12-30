CREATE TABLE diff_dcp (id integer PRIMARY KEY);
CREATE TABLE diff_dcc (id integer PRIMARY KEY, pid integer REFERENCES diff_dcp(id));
INSERT INTO diff_dcp VALUES (1);
INSERT INTO diff_dcc VALUES (10, 1);
DROP TABLE diff_dcp CASCADE;
INSERT INTO diff_dcc VALUES (11, 999);
SELECT id FROM diff_dcc ORDER BY id;
CREATE INDEX diff_dcc_pid_idx ON diff_dcc (pid);
DROP INDEX diff_dcc_pid_idx CASCADE;
