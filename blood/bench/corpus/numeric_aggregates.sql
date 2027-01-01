CREATE TABLE diff_na (id integer PRIMARY KEY, grp text, big bigint, n numeric);
INSERT INTO diff_na VALUES
  (1, 'a', 9223372036854775807, '1.20'),
  (2, 'a', 9223372036854775807, '3.4'),
  (3, 'a', NULL, NULL),
  (4, 'b', -9223372036854775808, '0.005'),
  (5, 'b', -9223372036854775808, '-0.005'),
  (6, 'b', NULL, '0.000'),
  (7, 'c', 0, NULL);
SELECT sum(big), avg(big), sum(n), avg(n) FROM diff_na;
SELECT grp, sum(big), avg(big), sum(n), avg(n) FROM diff_na GROUP BY grp ORDER BY grp;
SELECT sum(big) FILTER (WHERE n IS NOT NULL), avg(n) FILTER (WHERE big IS NOT NULL) FROM diff_na;
SELECT grp, sum(big) FILTER (WHERE n IS NOT NULL), avg(n) FILTER (WHERE big IS NOT NULL) FROM diff_na GROUP BY grp ORDER BY grp;
SELECT sum(DISTINCT big), avg(DISTINCT big), sum(DISTINCT n), avg(DISTINCT n) FROM diff_na;
SELECT sum(big), avg(big), sum(n), avg(n) FROM diff_na WHERE id > 99;
SELECT sum(n), avg(n) FROM diff_na WHERE id = 7;
SELECT sum(n) FROM diff_na WHERE id IN (4, 5, 6);
SELECT avg(n) FROM diff_na WHERE id IN (4, 5, 6);
SELECT avg(big) FROM diff_na WHERE id = 1;
SELECT avg(n) FROM diff_na WHERE id = 1;
SELECT avg(n) FROM diff_na WHERE id IN (1, 2);
SELECT avg(big) FROM diff_na WHERE grp = 'a';
SELECT sum(big), avg(big) FROM diff_na WHERE grp = 'b';
SELECT grp FROM diff_na GROUP BY grp HAVING sum(n) IS NULL ORDER BY grp;
SELECT grp FROM diff_na GROUP BY grp HAVING sum(big) > 1000000000000000000 ORDER BY grp;
SELECT avg(id) FROM diff_na WHERE id = 1;
SELECT 0::numeric - '0.005'::numeric, '-0.005'::numeric + 0::numeric;
