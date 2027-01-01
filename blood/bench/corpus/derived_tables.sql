CREATE TABLE diff_dt (id integer PRIMARY KEY, tier integer, v integer);
INSERT INTO diff_dt VALUES (1, 1, 10), (2, 2, 20), (3, 1, 30), (4, 3, 40);
SELECT * FROM (SELECT id, v FROM diff_dt WHERE tier = 1) AS sub ORDER BY id;
SELECT sub.id, sub.v FROM (SELECT id, v FROM diff_dt) AS sub WHERE sub.id > 1 ORDER BY sub.id;
SELECT * FROM (SELECT id FROM diff_dt) ORDER BY id;
SELECT * FROM (SELECT id, v FROM diff_dt) AS sub(a, b) ORDER BY a;
SELECT sub.id, d.v FROM (SELECT id FROM diff_dt WHERE tier = 1) AS sub JOIN diff_dt d ON sub.id = d.id ORDER BY sub.id;
SELECT * FROM diff_dt, (SELECT id AS did FROM diff_dt WHERE tier = 2) AS sub ORDER BY diff_dt.id;
SELECT id FROM diff_dt WHERE id IN (SELECT id FROM (SELECT id FROM diff_dt WHERE tier = 1) AS sub) ORDER BY id;
