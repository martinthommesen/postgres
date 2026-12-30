CREATE TABLE diff_time (id integer PRIMARY KEY, t time, label text);
INSERT INTO diff_time VALUES
  (1, '03:04:05', 'a'),
  (2, TIME '23:59:59.5', 'b'),
  (3, '00:00:00.123456', 'c'),
  (4, '12:30', 'd'),
  (5, NULL, 'e');
SELECT id, t FROM diff_time ORDER BY t;
SELECT id FROM diff_time WHERE t >= TIME '12:00:00' ORDER BY t;
SELECT id FROM diff_time WHERE t BETWEEN TIME '03:00:00' AND TIME '12:30:00' ORDER BY id;
SELECT id FROM diff_time WHERE t IS DISTINCT FROM TIME '23:59:59.5' ORDER BY id;
SELECT id FROM diff_time WHERE t IN (TIME '03:04:05', TIME '00:00:00.123456') ORDER BY id;
SELECT min(t), max(t), count(t) FROM diff_time;
SELECT t, count(*) FROM diff_time GROUP BY t ORDER BY t;
CREATE INDEX diff_time_idx ON diff_time (t);
SELECT id FROM diff_time WHERE t = TIME '23:59:59.5';
SELECT TIME '00:00:00';
CREATE TABLE diff_copy_time (t time);
INSERT INTO diff_copy_time VALUES ('12:34:56.5'), (NULL);
COPY diff_copy_time TO STDOUT;
