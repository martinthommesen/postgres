CREATE TABLE diff_mt (id int PRIMARY KEY, val int, note text);
CREATE TABLE diff_ms (id int, val int, note text, del bool);
INSERT INTO diff_mt VALUES (1, 10, 'one'), (2, 20, 'two'), (3, 30, 'three');
INSERT INTO diff_ms VALUES (1, 11, 'uno', false), (2, 22, 'dos', true), (4, 44, 'cuatro', false), (5, 55, 'cinco', true);
MERGE INTO diff_mt AS t USING diff_ms AS s ON t.id = s.id
WHEN MATCHED AND s.del THEN DELETE
WHEN MATCHED THEN UPDATE SET val = s.val, note = s.note
WHEN NOT MATCHED AND s.del THEN DO NOTHING
WHEN NOT MATCHED THEN INSERT (id, val, note) VALUES (s.id, s.val, s.note);
SELECT id, val, note FROM diff_mt ORDER BY id;
MERGE INTO diff_mt t USING (SELECT id, val, note FROM diff_ms WHERE del = false) AS s ON t.id = s.id
WHEN MATCHED THEN UPDATE SET note = s.note || '-u'
WHEN NOT MATCHED BY SOURCE AND t.id > 2 THEN UPDATE SET val = -t.val
WHEN NOT MATCHED BY TARGET THEN INSERT (id, val, note) VALUES (s.id, s.val, s.note);
SELECT id, val, note FROM diff_mt ORDER BY id;
MERGE INTO diff_mt t USING (SELECT id, val FROM diff_ms WHERE id = 1) AS s ON t.id = s.id
WHEN MATCHED THEN UPDATE SET val = s.val + 1
RETURNING t.id, t.val, s.id AS sid, t.val + s.val AS total;
SELECT id, val FROM diff_mt ORDER BY id;
MERGE INTO diff_mt t USING diff_ms s ON t.id = s.id
WHEN MATCHED AND s.id = 1 THEN DO NOTHING
WHEN MATCHED AND s.id = 2 THEN DELETE
WHEN NOT MATCHED BY SOURCE AND t.id = 4 THEN DELETE;
SELECT id, val, note FROM diff_mt ORDER BY id;
CREATE TABLE diff_mt2 (id int PRIMARY KEY, v int);
CREATE TABLE diff_ms2 (id int, v int);
INSERT INTO diff_mt2 VALUES (1, 10), (2, 20);
INSERT INTO diff_ms2 VALUES (1, 100), (3, 300);
MERGE INTO diff_mt2 USING diff_ms2 ON diff_mt2.id = diff_ms2.id
WHEN MATCHED THEN UPDATE SET v = diff_ms2.v
WHEN NOT MATCHED BY SOURCE THEN UPDATE SET v = -1;
SELECT id, v FROM diff_mt2 ORDER BY id;
MERGE INTO diff_mt2 t USING diff_ms2 s ON t.id = s.id
WHEN NOT MATCHED BY SOURCE THEN DELETE
RETURNING s.*, t.*;
MERGE INTO diff_mt2 t USING diff_ms2 s ON t.id = s.id
WHEN NOT MATCHED BY TARGET THEN INSERT VALUES (s.id, s.v)
RETURNING t.*;
SELECT id, v FROM diff_mt2 ORDER BY id;
