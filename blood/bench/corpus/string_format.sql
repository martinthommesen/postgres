SELECT format('Hello %s', 'world'), format('%s-%s', 1, 2), format('100%%'), format('%I', 'a b'), format('%L', 'O''Brien'), concat_ws('-', 'a', NULL, 'b', 1);
CREATE TABLE diff_fmt (id integer PRIMARY KEY, name text, n integer);
INSERT INTO diff_fmt VALUES (1,'Alice',10),(2,NULL,20);
SELECT id, format('name=%s n=%s', name, n), concat_ws('-', name, n), format('%s', name) FROM diff_fmt ORDER BY id;
SELECT id FROM diff_fmt WHERE format('%s', id) = '1' ORDER BY id;
