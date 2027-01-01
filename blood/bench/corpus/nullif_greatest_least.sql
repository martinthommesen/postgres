SELECT nullif(1,1), nullif(1,2), nullif(NULL,1), nullif(1,NULL);
SELECT greatest(1,5,3), least(1,5,3), greatest(NULL,5,3), least(NULL,5,3), greatest(NULL,NULL);
SELECT greatest('a','c','b'), least('a','c','b');
CREATE TABLE diff_gf (id integer PRIMARY KEY, v integer, label text);
INSERT INTO diff_gf VALUES (1, 10, 'b'), (2, 20, 'a'), (3, NULL, NULL);
SELECT id, greatest(v, 15), least(v, 15), nullif(v, 20) FROM diff_gf ORDER BY id;
SELECT id FROM diff_gf WHERE nullif(v, 20) IS NULL ORDER BY id;
SELECT id FROM diff_gf WHERE greatest(v, 15) = 20 ORDER BY id;
