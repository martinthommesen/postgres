SELECT length('hello'), octet_length('héllo'), lower('HeLLo'), upper('HeLLo'), abs(-7), abs(-2.5), coalesce(NULL, NULL, 5, 6), concat('a', NULL, 'b', 3);
SELECT jsonb_typeof('{"a":1}'::jsonb), jsonb_set('{"a":1}'::jsonb, '{a}', '2'::jsonb);
SELECT array_dims('[0:1]={10,20}'::int[]), array_position('{10,20}'::int[], 20);
SELECT length(lower('ABC'));
CREATE TABLE diff_scalar_fns (id integer PRIMARY KEY, label text);
INSERT INTO diff_scalar_fns VALUES (abs(-1), upper('one')), (abs(-2), lower('TWO'));
SELECT id, label, length(label), upper(label) FROM diff_scalar_fns ORDER BY id;
SELECT id FROM diff_scalar_fns WHERE id = abs(-2) ORDER BY id;
