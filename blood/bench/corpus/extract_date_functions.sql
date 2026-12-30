SELECT extract(year FROM DATE '2024-02-29'), extract(month FROM DATE '2024-02-29'), extract(day FROM DATE '2024-02-29'), extract(dow FROM DATE '2024-02-29'), extract(doy FROM DATE '2024-02-29'), extract(quarter FROM DATE '2024-02-29'), extract(epoch FROM DATE '1970-01-02');
SELECT extract(hour FROM TIME '12:34:56.5'), extract(minute FROM TIME '12:34:56.5'), extract(second FROM TIME '12:34:56.5'), date_part('hour', TIME '12:34:56.5');
SELECT extract(year FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(month FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(day FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(hour FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(minute FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(second FROM TIMESTAMP '2024-03-01 05:06:07.25'), extract(epoch FROM TIMESTAMP '1970-01-01 00:00:10');
SELECT extract(year FROM INTERVAL '2 years 3 months'), extract(month FROM INTERVAL '2 years 3 months'), extract(day FROM INTERVAL '5 days 4 hours'), extract(hour FROM INTERVAL '5 days 4 hours'), date_part('epoch', INTERVAL '1 day');
CREATE TABLE diff_extract_dt (id integer PRIMARY KEY, d date, ts timestamp, tm time);
INSERT INTO diff_extract_dt VALUES (1,'2024-02-29','2024-03-01 05:06:07.25','12:34:56.5'),(2,NULL,NULL,NULL);
SELECT id, extract(year FROM d), date_part('dow', d), extract(hour FROM ts), extract(second FROM ts) FROM diff_extract_dt ORDER BY id;
SELECT id FROM diff_extract_dt WHERE extract(year FROM d) = 2024 OR date_part('hour', tm) = 12 ORDER BY id;
