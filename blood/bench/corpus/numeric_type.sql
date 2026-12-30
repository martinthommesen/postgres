CREATE TABLE diff_numeric (id integer PRIMARY KEY, n numeric, label text);
INSERT INTO diff_numeric VALUES
  (1, '123.450', 'a'),
  (2, '-0.0010', 'b'),
  (3, '100000000000000000000000000000.5', 'c'),
  (4, '00042', 'd'),
  (5, '+7.5', 'e'),
  (6, '.5', 'f'),
  (7, '0.00', 'g'),
  (8, NULL, 'h');
SELECT id, n FROM diff_numeric ORDER BY n;
SELECT id FROM diff_numeric WHERE n >= NUMERIC '7.5' ORDER BY n;
SELECT id FROM diff_numeric WHERE n BETWEEN NUMERIC '0' AND NUMERIC '42' ORDER BY n;
SELECT id FROM diff_numeric WHERE n IS DISTINCT FROM NUMERIC '7.50' ORDER BY id;
SELECT id FROM diff_numeric WHERE n IN (NUMERIC '0', NUMERIC '7.50') ORDER BY id;
SELECT min(n), max(n), count(n) FROM diff_numeric;
SELECT n, count(*) FROM diff_numeric GROUP BY n ORDER BY n;
CREATE INDEX diff_numeric_idx ON diff_numeric (n);
SELECT id FROM diff_numeric WHERE n = NUMERIC '7.50';
SELECT NUMERIC '.5';
CREATE TABLE diff_copy_numeric (n numeric);
INSERT INTO diff_copy_numeric VALUES ('1.50'), (NULL), ('-000.25');
COPY diff_copy_numeric TO STDOUT;
SELECT NUMERIC '1.20' + NUMERIC '3.4';
SELECT NUMERIC '1.20' - NUMERIC '3.4';
SELECT NUMERIC '1.20' * NUMERIC '3.4';
SELECT NUMERIC '1.2' + 3;
SELECT -NUMERIC '1.20';
SELECT NUMERIC '99999999999999999999' + NUMERIC '1';
SELECT NUMERIC '12345678901234567890' * NUMERIC '2';
