CREATE TABLE diff_dates (id integer PRIMARY KEY, d date, label text);
INSERT INTO diff_dates VALUES
  (1, '2024-01-02', 'a'),
  (2, DATE '2023-12-31', 'b'),
  (3, '2024-02-29', 'c'),
  (4, NULL, 'd');
SELECT id, d FROM diff_dates ORDER BY d;
SELECT id FROM diff_dates WHERE d >= DATE '2024-01-01' ORDER BY d;
SELECT id FROM diff_dates WHERE d BETWEEN DATE '2023-12-31' AND DATE '2024-01-02' ORDER BY id;
SELECT id FROM diff_dates WHERE d IS DISTINCT FROM DATE '2024-02-29' ORDER BY id;
SELECT id FROM diff_dates WHERE d IS NOT DISTINCT FROM NULL ORDER BY id;
SELECT id FROM diff_dates WHERE d IN (DATE '2023-12-31', DATE '2024-02-29') ORDER BY id;
SELECT min(d), max(d), count(d) FROM diff_dates;
SELECT d, count(*) FROM diff_dates GROUP BY d ORDER BY d;
CREATE INDEX diff_dates_d_idx ON diff_dates (d);
SELECT id FROM diff_dates WHERE d = DATE '2024-02-29';
SELECT DATE '1970-01-01';
CREATE TABLE diff_copy_dates (d date);
INSERT INTO diff_copy_dates VALUES ('2024-02-29'), (NULL);
COPY diff_copy_dates TO STDOUT;
