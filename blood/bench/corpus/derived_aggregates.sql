CREATE TABLE diff_dagg (id integer PRIMARY KEY, tier integer, v integer);
INSERT INTO diff_dagg VALUES (1, 1, 10), (2, 2, 20), (3, 1, 30), (4, 3, 40);
SELECT count(*) FROM (SELECT id FROM diff_dagg WHERE tier = 1) AS sub;
SELECT sum(v), min(v), max(v), avg(v) FROM (SELECT id, v FROM diff_dagg WHERE id > 1) AS sub;
SELECT sum(v) FROM (SELECT id, v FROM diff_dagg) AS sub WHERE id > 1;
SELECT tier, count(*) FROM (SELECT id, tier FROM diff_dagg) AS sub GROUP BY tier ORDER BY tier;
SELECT tier, sum(v) FROM (SELECT id, tier, v FROM diff_dagg) AS sub GROUP BY tier HAVING count(*) > 1 ORDER BY tier;
SELECT id, (SELECT count(*) FROM (SELECT id FROM diff_dagg WHERE tier = 1) AS sub) AS c FROM diff_dagg ORDER BY id;
