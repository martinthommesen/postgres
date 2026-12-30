CREATE TABLE diff_hav (id integer PRIMARY KEY, grp text, n integer);
INSERT INTO diff_hav VALUES (1,'a',10),(2,'a',20),(3,'b',5),(4,'b',5),(5,'c',100);
SELECT grp, count(*), sum(n) FROM diff_hav GROUP BY grp HAVING NOT (count(*) = 1) OR sum(n) > 100 ORDER BY grp;
SELECT grp, count(*) FROM diff_hav GROUP BY grp HAVING (count(*) >= 2 AND sum(n) < 25) OR max(n) = 100 ORDER BY grp;
SELECT grp FROM diff_hav GROUP BY grp HAVING max(n) > min(n) * 1.5 ORDER BY grp;
SELECT grp FROM diff_hav GROUP BY grp HAVING sum(n) IS NOT NULL ORDER BY grp;
