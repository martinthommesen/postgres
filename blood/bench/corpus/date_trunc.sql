SELECT date_trunc('year', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('quarter', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('month', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('week', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('day', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('hour', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('minute', TIMESTAMP '2024-03-15 10:20:30.5'), date_trunc('second', TIMESTAMP '2024-03-15 10:20:30.5');
CREATE TABLE diff_truncs (id integer PRIMARY KEY, ts timestamp, ts2 timestamp);
INSERT INTO diff_truncs VALUES (1,'2024-03-15 10:20:30.5','2024-03-15 00:00:00'),(2,'2023-11-02 23:59:59','2023-11-02 00:00:00'),(3,NULL,NULL);
SELECT id, date_trunc('month', ts), date_trunc('week', ts), date_trunc('hour', ts2) FROM diff_truncs ORDER BY id;
SELECT id FROM diff_truncs WHERE date_trunc('year', ts) = TIMESTAMP '2024-01-01 00:00:00' ORDER BY id;
