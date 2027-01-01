CREATE TABLE diff_lt (id integer PRIMARY KEY, n integer);
INSERT INTO diff_lt VALUES (1, 2), (2, 3), (3, 0);
CREATE TABLE diff_lv (id integer PRIMARY KEY, v integer);
INSERT INTO diff_lv VALUES (1,10),(2,20),(3,30),(4,40),(5,50),(6,60);
SELECT diff_lt.id, s.v FROM diff_lt CROSS JOIN LATERAL (SELECT v FROM diff_lv WHERE id >= diff_lt.id * 2 AND id <= diff_lt.id * 2 + diff_lt.n - 1) AS s ORDER BY s.v;
SELECT diff_lt.id, s.v FROM diff_lt LEFT JOIN LATERAL (SELECT v FROM diff_lv WHERE id >= diff_lt.id * 2 AND id <= diff_lt.id * 2 + diff_lt.n - 1) AS s ON true ORDER BY s.v;
SELECT diff_lt.id, s.v FROM diff_lt, LATERAL (SELECT v FROM diff_lv WHERE id >= diff_lt.id * 2 AND id <= diff_lt.id * 2 + diff_lt.n - 1) AS s ORDER BY s.v;
SELECT diff_lt.id, s.x FROM diff_lt CROSS JOIN LATERAL (SELECT v AS x FROM diff_lv WHERE id >= diff_lt.id * 2 AND id <= diff_lt.id * 2 + diff_lt.n - 1) AS s ORDER BY s.x;
SELECT diff_lt.id, s.v FROM diff_lt CROSS JOIN LATERAL (SELECT v FROM diff_lv WHERE id >= diff_lt.id * 2 AND id <= diff_lt.id * 2 + diff_lt.n - 1) AS s WHERE s.v >= 40 ORDER BY s.v;
