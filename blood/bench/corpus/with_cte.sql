CREATE TABLE diff_wc (id integer PRIMARY KEY, v integer);
INSERT INTO diff_wc VALUES (1,10),(2,20),(3,30);
WITH filtered AS (SELECT id, v FROM diff_wc WHERE v > 10) SELECT id, v FROM filtered ORDER BY id;
WITH a AS (SELECT id, v FROM diff_wc WHERE v >= 20), b AS (SELECT id, v FROM a WHERE v = 20) SELECT id, v FROM b ORDER BY id;
WITH x AS (SELECT id FROM diff_wc WHERE id = 1) SELECT id FROM x AS y ORDER BY id;
WITH filtered AS (SELECT id, v FROM diff_wc WHERE v > 10) SELECT count(*), sum(v) FROM filtered;
WITH f AS (SELECT id, v FROM diff_wc WHERE v >= 20) SELECT diff_wc.id, f.v FROM diff_wc JOIN f ON diff_wc.id = f.id ORDER BY diff_wc.id;
WITH cte(a, b) AS (SELECT id, v FROM diff_wc WHERE v >= 20) SELECT a, b FROM cte ORDER BY a;
