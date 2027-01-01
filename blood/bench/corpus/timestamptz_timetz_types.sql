SELECT '2024-01-02 03:04:05+02'::timestamptz = '2024-01-02 01:04:05+00'::timestamptz;
SELECT TIMESTAMPTZ '2024-01-02 03:04:05+02' = TIMESTAMPTZ '2024-01-02 01:04:05Z';
SELECT timezone('UTC', '2024-01-02 03:04:05+02'::timestamptz), timezone('UTC', TIMESTAMPTZ '2024-06-30 12:00:00-04');
SELECT extract(epoch from '2024-01-02 03:04:05+02'::timestamptz), extract(epoch from '1970-01-01 00:00:00+00'::timestamptz);
SELECT '12:30:00+02'::timetz, TIMETZ '12:30:00-05', '12:30:00+02'::timetz = '10:30:00+00'::timetz;
SELECT '12:30:00+02'::timetz::text, '12:30:00+02'::timetz::time;
SELECT extract(epoch from '12:30:00+02'::timetz), extract(hour from '12:30:00+02'::timetz);
CREATE TABLE diff_tstz (id integer PRIMARY KEY, ts timestamptz, tz timetz);
INSERT INTO diff_tstz VALUES
  (1, '2024-01-02 03:04:05+02', '12:30:00+02'),
  (2, TIMESTAMPTZ '2023-12-31 23:59:59.5Z', TIMETZ '08:00:00-05'),
  (3, '2024-02-29 00:00:00.123456+00', NULL),
  (4, NULL, '00:00:00+00');
SELECT id, timezone('UTC', ts), tz FROM diff_tstz ORDER BY ts;
SELECT id FROM diff_tstz WHERE ts >= TIMESTAMPTZ '2024-01-01 00:00:00+00' ORDER BY ts;
SELECT timezone('UTC', min(ts)), timezone('UTC', max(ts)), count(ts) FROM diff_tstz;
SELECT timezone('UTC', ts), count(*) FROM diff_tstz GROUP BY ts ORDER BY ts;
CREATE INDEX diff_tstz_idx ON diff_tstz (ts);
SELECT id FROM diff_tstz WHERE ts = TIMESTAMPTZ '2024-01-02 01:04:05Z';
CREATE TABLE diff_copy_timetz (tz timetz);
INSERT INTO diff_copy_timetz VALUES ('12:30:00+02'), ('08:00:00-05'), (NULL);
COPY diff_copy_timetz TO STDOUT;
