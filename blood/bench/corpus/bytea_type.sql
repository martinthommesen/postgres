CREATE TABLE diff_bytea (id integer PRIMARY KEY, data bytea);
INSERT INTO diff_bytea VALUES
  (1, '\xDEADBEEF'),
  (2, BYTEA '\x00ff'),
  (3, '\000\001\377'),
  (4, '\x'),
  (5, NULL),
  (6, 'abc');
SELECT id, data FROM diff_bytea ORDER BY data;
SELECT id FROM diff_bytea WHERE data >= BYTEA '\x00ff' ORDER BY data;
SELECT id FROM diff_bytea WHERE data = BYTEA '\xdeadbeef';
SELECT id FROM diff_bytea WHERE data IN (BYTEA '\xdeadbeef', BYTEA '\x') ORDER BY id;
SELECT id FROM diff_bytea WHERE data IS DISTINCT FROM BYTEA '\xdeadbeef' ORDER BY id;
SELECT min(data), max(data), count(data) FROM diff_bytea;
SELECT data, count(*) FROM diff_bytea GROUP BY data ORDER BY data;
CREATE INDEX diff_bytea_idx ON diff_bytea (data);
SELECT id FROM diff_bytea WHERE data = BYTEA '\xdeadbeef';
SELECT BYTEA '\xDEADBEEF';
CREATE TABLE diff_copy_bytea (data bytea);
INSERT INTO diff_copy_bytea VALUES ('\xdeadbeef'), (NULL);
COPY diff_copy_bytea TO STDOUT;
