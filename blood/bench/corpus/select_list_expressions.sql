CREATE TABLE diff_selx (id integer PRIMARY KEY, n integer, f double precision, label text);
INSERT INTO diff_selx VALUES (1,10,1.5,'Alpha'),(2,20,2.5,'beta'),(3,NULL,3.5,NULL);
SELECT id, n + 1 AS next_n, n * 2 + 1 AS scaled, -n AS neg FROM diff_selx ORDER BY id;
SELECT id, n::text AS nt, f * 2 AS d, length(label) + 1 AS l1 FROM diff_selx ORDER BY id;
SELECT id, 42 AS answer, 'hi' AS greeting FROM diff_selx ORDER BY id;
SELECT id, DATE '2024-01-02' AS d FROM diff_selx ORDER BY id;
