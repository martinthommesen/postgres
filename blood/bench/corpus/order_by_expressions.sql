CREATE TABLE diff_orde (id integer PRIMARY KEY, label text, n integer);
INSERT INTO diff_orde VALUES (1,'Beta',10),(2,'alpha',20),(3,'Gamma',5),(4,'delta',20);
SELECT id FROM diff_orde ORDER BY lower(label);
SELECT id FROM diff_orde ORDER BY n + 1 DESC, id ASC;
SELECT id, n * 2 AS doubled FROM diff_orde ORDER BY doubled DESC, id;
SELECT id FROM diff_orde ORDER BY length(label) DESC, id;
SELECT id FROM diff_orde ORDER BY n % 2, id;
