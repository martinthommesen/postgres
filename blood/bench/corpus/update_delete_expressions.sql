CREATE TABLE diff_upd (id integer PRIMARY KEY, n integer, f double precision, label text, note text);
INSERT INTO diff_upd VALUES (1,10,1.5,'alpha',NULL),(2,20,2.5,'beta','x'),(3,30,3.5,'gamma','y');
UPDATE diff_upd SET n = n + 5, f = f * 2, label = upper(label) WHERE n >= 20 AND note IS NOT NULL;
SELECT id, n, f, label, note FROM diff_upd ORDER BY id;
UPDATE diff_upd SET note = label WHERE id = 1;
UPDATE diff_upd SET n = greatest(n, 100) WHERE label LIKE 'B%';
SELECT id, n, note FROM diff_upd ORDER BY id;
DELETE FROM diff_upd WHERE n > 30 AND label LIKE 'G%';
SELECT id FROM diff_upd ORDER BY id;
