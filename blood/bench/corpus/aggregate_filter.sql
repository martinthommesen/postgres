CREATE TABLE diff_af (id integer PRIMARY KEY, grp text, v integer);
INSERT INTO diff_af VALUES (1,'a',10),(2,'a',20),(3,'a',30),(4,'b',5),(5,'b',NULL),(6,'b',15);
SELECT count(*) FILTER (WHERE v > 10), sum(v) FILTER (WHERE grp = 'a'), avg(v) FILTER (WHERE v IS NOT NULL), min(v) FILTER (WHERE v > 5), max(v) FILTER (WHERE grp = 'b') FROM diff_af;
SELECT grp, count(*) FILTER (WHERE v > 10) AS high, sum(v) FILTER (WHERE v <= 10) AS low FROM diff_af GROUP BY grp ORDER BY grp;
SELECT count(DISTINCT v) FILTER (WHERE v >= 10) FROM diff_af;
SELECT count(*) FILTER (WHERE v > 10) FROM (SELECT v FROM diff_af WHERE grp = 'a') AS d;
SELECT count(*) FILTER (WHERE v > 100), sum(v) FILTER (WHERE v > 100) FROM diff_af;
