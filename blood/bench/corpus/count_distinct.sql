CREATE TABLE diff_cd (id integer PRIMARY KEY, grp text, n integer);
INSERT INTO diff_cd VALUES (1,'a',10),(2,'a',10),(3,'a',20),(4,'b',5),(5,'b',NULL),(6,'c',NULL);
SELECT count(*), count(n), count(DISTINCT n) FROM diff_cd;
SELECT grp, count(*), count(DISTINCT n), sum(DISTINCT n) FROM diff_cd GROUP BY grp ORDER BY grp;
SELECT count(DISTINCT grp) FROM diff_cd;
