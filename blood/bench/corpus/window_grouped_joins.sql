CREATE TABLE wy (id int, g text, n int, f float8, d date, ts timestamp, b bool);
INSERT INTO wy VALUES
 (1,'a',1,1.5,'2024-01-01','2024-01-01 00:00:00',true),
 (2,'a',2,2.5,'2024-01-02','2024-01-01 12:00:00',false),
 (3,'a',2,NULL,'2024-01-04','2024-01-03 00:00:00',true),
 (4,'a',5,5.0,'2024-01-10','2024-01-05 00:00:00',NULL),
 (5,'b',NULL,NULL,'2024-02-01',NULL,NULL),
 (6,'b',10,10.0,'2024-02-03','2024-02-03 00:00:00',false),
 (7,'b',20,-1.0,'2024-02-10','2024-02-10 00:00:00',true);
SELECT g, count(*) AS c, rank() OVER (ORDER BY count(*), g) AS rk, cume_dist() OVER (ORDER BY count(*)) AS cd, sum(count(*)) OVER () AS tot FROM wy GROUP BY g HAVING count(*) > 0 ORDER BY g;
SELECT g, max(n) AS mx, row_number() OVER (ORDER BY max(n) DESC NULLS LAST, g) AS rn, dense_rank() OVER (ORDER BY max(n) DESC NULLS LAST) AS dr FROM wy WHERE id > 1 GROUP BY g ORDER BY g;
SELECT g, count(*) AS c FROM wy GROUP BY g HAVING count(*) = 2 ORDER BY rank() OVER (ORDER BY g) DESC;
SELECT DISTINCT g, sum(n) OVER (PARTITION BY g) AS s FROM wy ORDER BY g;
SELECT id, n FROM wy WHERE n IS NOT NULL ORDER BY row_number() OVER (ORDER BY n DESC, id);
SELECT id, row_number_alias FROM (SELECT id, row_number() OVER (PARTITION BY g ORDER BY n, id) AS row_number_alias FROM wy) AS sub WHERE row_number_alias <= 2 ORDER BY id;
WITH ranked AS (SELECT id, g, row_number() OVER (PARTITION BY g ORDER BY n, id) AS rn FROM wy) SELECT id, g, rn FROM ranked WHERE rn = 1 ORDER BY id;
CREATE VIEW wview AS SELECT id, g, rank() OVER (PARTITION BY g ORDER BY n) AS rk FROM wy;
SELECT id, g, rk FROM wview ORDER BY id;
CREATE TABLE wj1 (id int, grp text, v int);
CREATE TABLE wj2 (id int, grp2 text, w int);
INSERT INTO wj1 VALUES (1,'a',10),(2,'a',20),(3,'b',5),(4,'b',15),(5,'c',7);
INSERT INTO wj2 VALUES (1,'x',100),(2,'x',200),(4,'y',50),(6,'y',60);
SELECT wj1.id, wj1.grp, wj2.w, row_number() OVER (PARTITION BY wj1.grp ORDER BY wj1.v) AS rn, sum(wj1.v) OVER (PARTITION BY wj1.grp) AS sv FROM wj1 JOIN wj2 ON wj1.id = wj2.id ORDER BY wj1.id;
SELECT wj1.id, wj1.grp, wj2.w, rank() OVER (ORDER BY wj2.w DESC NULLS LAST) AS rk, count(*) OVER () AS c FROM wj1 LEFT JOIN wj2 ON wj1.id = wj2.id ORDER BY wj1.id;
SELECT wj1.grp, sum(wj2.w) AS sw, rank() OVER (ORDER BY sum(wj2.w) DESC NULLS LAST) AS rk FROM wj1 LEFT JOIN wj2 ON wj1.id = wj2.id GROUP BY wj1.grp ORDER BY wj1.grp;
SELECT s.n, row_number() OVER (ORDER BY s.n) AS rn, sum(s.n) OVER (ORDER BY s.n ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS sm FROM generate_series(1, 4) AS s(n) ORDER BY s.n;
SELECT id, row_number() OVER (PARTITION BY g ORDER BY n) AS rn FROM wy WHERE g = 'nope' ORDER BY id;
CREATE TABLE wm1 (id int, x int);
CREATE TABLE wm2 (id int, y int);
CREATE TABLE wm3 (id int, z int);
INSERT INTO wm1 VALUES (1,10),(2,20),(3,30);
INSERT INTO wm2 VALUES (1,100),(2,200),(4,400);
INSERT INTO wm3 VALUES (1,1000),(3,3000);
SELECT wm1.id, wm2.y, wm3.z, row_number() OVER (ORDER BY wm1.id), sum(wm1.x) OVER () FROM wm1, wm2, wm3 WHERE wm1.id = wm2.id AND wm1.id = wm3.id ORDER BY wm1.id;
SELECT * FROM (VALUES (3,'c'),(1,'a'),(2,'b')) AS v(n, s) ORDER BY n;
SELECT n, row_number() OVER (ORDER BY n) FROM (VALUES (3),(1),(2)) AS v(n) ORDER BY n;
CREATE TABLE wctas AS SELECT id, row_number() OVER (ORDER BY id) AS rn FROM wm1;
SELECT * FROM wctas ORDER BY id;
CREATE TABLE winsert (id int, rn bigint);
INSERT INTO winsert SELECT id, rank() OVER (ORDER BY x DESC) FROM wm1;
SELECT * FROM winsert ORDER BY id;
SELECT id, row_number() OVER (ORDER BY id) FROM wm1 UNION ALL SELECT id, rank() OVER (ORDER BY x) FROM wm1 ORDER BY 1, 2;
WITH RECURSIVE wr(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM wr WHERE n < 4) SELECT n, sum(n) OVER (ORDER BY n ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) FROM wr ORDER BY n;
SELECT m.n, m.rn FROM (SELECT n, row_number() OVER (ORDER BY n) AS rn FROM (VALUES (5),(3),(4)) AS v(n)) AS m ORDER BY m.rn;
SELECT id, bool_and(b) OVER (), bool_or(b) OVER () FROM wy ORDER BY id;
SELECT id, min(n) OVER (), max(n) OVER () FROM wy ORDER BY id;
SELECT id, row_number() OVER (w1 ORDER BY id), sum(n) OVER w2 FROM wy WINDOW w1 AS (PARTITION BY g), w2 AS (w1 ORDER BY n, id) ORDER BY id;
SELECT id, row_number() OVER (w1 ORDER BY id DESC), sum(n) OVER (w1 ORDER BY n ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) FROM wy WINDOW w1 AS (PARTITION BY g) ORDER BY id;
SELECT id, row_number() OVER (PARTITION BY n % 2 ORDER BY abs(n) DESC, id), sum(CASE WHEN n > 2 THEN n ELSE 0 END) OVER (ORDER BY n % 3, id) FROM wy ORDER BY id;
SELECT id, row_number() OVER w FROM wy WINDOW w AS () ORDER BY id;
SELECT g, sum(n) AS s, sum(sum(n)) FILTER (WHERE g <> 'b') OVER (ORDER BY g) AS sf, count(*) FILTER (WHERE g = 'a') OVER () AS cf FROM wy GROUP BY g ORDER BY g;
SELECT rank() OVER (ORDER BY count(*)) FROM wy;
SELECT sum(sum(n)) OVER (), count(*) FROM wy;
SELECT row_number() OVER (), count(*) FROM wy WHERE n > 999;
SELECT count(*) OVER () FROM wy WHERE n > 999;
