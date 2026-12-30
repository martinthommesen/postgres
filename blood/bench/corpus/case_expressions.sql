CREATE TABLE diff_caset (id integer PRIMARY KEY, n integer, label text);
INSERT INTO diff_caset VALUES (1,10,'Alpha'),(2,20,NULL),(3,NULL,'gamma');
SELECT id, CASE WHEN n IS NULL THEN -1 WHEN n >= 20 THEN 2 ELSE 1 END AS bucket FROM diff_caset ORDER BY id;
SELECT id, CASE n WHEN 10 THEN 'ten' WHEN 20 THEN 'twenty' ELSE 'other' END AS word FROM diff_caset ORDER BY id;
SELECT id FROM diff_caset WHERE CASE WHEN n IS NULL THEN 0 ELSE n END >= 20 ORDER BY id;
SELECT id, CASE WHEN label IS NULL THEN upper('missing') ELSE lower(label) END AS l FROM diff_caset ORDER BY id;
SELECT id, CASE WHEN true THEN 1 ELSE CASE WHEN false THEN 2 ELSE 3 END END AS c FROM diff_caset ORDER BY id;
UPDATE diff_caset SET n = CASE WHEN n IS NULL THEN 0 ELSE n + 1 END;
SELECT id, n FROM diff_caset ORDER BY id;
