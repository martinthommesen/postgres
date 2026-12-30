CREATE TABLE diff_interval (id integer PRIMARY KEY, span interval, label text);
INSERT INTO diff_interval VALUES
  (1, '1 day', 'a'),
  (2, '2 hours', 'b'),
  (3, '1 year 2 months 3 days 4 hours 5 minutes 6 seconds', 'c'),
  (4, '1.5 seconds', 'd'),
  (5, '90 minutes', 'e'),
  (6, '1 week', 'f'),
  (7, '0', 'g'),
  (8, '-1 day 2 hours', 'h'),
  (9, '1 day -2 hours', 'i'),
  (10, '1 mon 1 day', 'j'),
  (11, NULL, 'k');
SELECT id, span FROM diff_interval ORDER BY id;
SELECT id FROM diff_interval WHERE span >= INTERVAL '1 day' ORDER BY span;
SELECT id FROM diff_interval WHERE span = INTERVAL '24 hours';
SELECT min(span), max(span), count(span) FROM diff_interval;
SELECT span, count(*) FROM diff_interval GROUP BY span ORDER BY span;
CREATE INDEX diff_interval_idx ON diff_interval (span);
SELECT id FROM diff_interval WHERE span = INTERVAL '90 minutes';
SELECT INTERVAL '2 hours';
CREATE TABLE diff_copy_interval (span interval);
INSERT INTO diff_copy_interval VALUES ('1 day 2 hours'), (NULL), ('-1 mon');
COPY diff_copy_interval TO STDOUT;
SELECT INTERVAL '1 day' + INTERVAL '2 hours';
SELECT INTERVAL '1 day' - INTERVAL '2 hours';
SELECT -INTERVAL '1 day';
SELECT INTERVAL '1 hour' * 2;
SELECT 2 * INTERVAL '1 hour';
SELECT INTERVAL '1 mon' + INTERVAL '1 day';
SELECT INTERVAL 'P1Y2M3DT4H5M6S';
SELECT INTERVAL 'P1Y';
SELECT INTERVAL 'PT1H';
SELECT INTERVAL 'P2W';
SELECT INTERVAL 'P1D';
SELECT INTERVAL 'PT0S';
SELECT INTERVAL 'P1.5D';
SELECT INTERVAL 'PT1.5S';
SELECT INTERVAL 'P-1D';
SELECT INTERVAL 'P0001-02-03T04:05:06';
