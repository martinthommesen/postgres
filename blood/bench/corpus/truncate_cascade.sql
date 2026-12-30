CREATE TABLE diff_tcp (id integer PRIMARY KEY);
CREATE TABLE diff_tcc (id integer PRIMARY KEY, pid integer REFERENCES diff_tcp(id));
INSERT INTO diff_tcp VALUES (1),(2);
INSERT INTO diff_tcc VALUES (10,1),(11,2);
TRUNCATE TABLE diff_tcp CASCADE;
SELECT count(*) FROM diff_tcp;
SELECT count(*) FROM diff_tcc;
