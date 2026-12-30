SELECT jsonb_build_object('a', 1, 'b', 'x'), jsonb_build_array(1, 'two', true, NULL), to_jsonb(42), jsonb_build_object('nested', jsonb_build_array(1, 2), 'ok', true), jsonb_build_object('a', 1, 'a', 2);
SELECT jsonb_build_object('q', 'a"b', 'slash', 'a\b');
SELECT to_jsonb('hello'::text), to_jsonb(true), to_jsonb(NULL::text), to_jsonb(ARRAY[1,2,3]);
CREATE TABLE diff_jb (id integer PRIMARY KEY, label text, n integer);
INSERT INTO diff_jb VALUES (1,'alpha',10),(2,NULL,20);
SELECT id, jsonb_build_object('n', n, 'id', id, 'label', label) AS doc, to_jsonb(label) AS lbl FROM diff_jb ORDER BY id;
SELECT id FROM diff_jb WHERE jsonb_build_object('n', n) = '{"n": 10}'::jsonb ORDER BY id;
