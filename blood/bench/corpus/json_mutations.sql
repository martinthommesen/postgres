CREATE TABLE diff_json_mut_obj (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_mut_obj VALUES
  (1, '{"a": 1, "b": 2}'),
  (2, '{"a": {"b": 1, "c": 2}}'),
  (4, '{"a": 1}');
SELECT id FROM diff_json_mut_obj WHERE doc - 'a' = '{"b": 2}'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_obj WHERE doc - 'missing' = '{"a": 1}'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_obj WHERE doc #- '{a,b}' = '{"a": {"c": 2}}'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_obj WHERE doc || '{"c": 3}'::jsonb = '{"a": 1, "b": 2, "c": 3}'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_obj WHERE doc || '{"a": 2}'::jsonb = '{"a": 2, "b": 2}'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_obj WHERE doc - ARRAY['a','x'] = '{"b": 2}'::jsonb ORDER BY id;
CREATE TABLE diff_json_mut_arr (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_mut_arr VALUES (3, '[1, 2, 3]');
SELECT id FROM diff_json_mut_arr WHERE doc - 1 = '[1, 3]'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_arr WHERE doc - -1 = '[1, 2]'::jsonb ORDER BY id;
SELECT id FROM diff_json_mut_arr WHERE doc || '[4]'::jsonb = '[1, 2, 3, 4]'::jsonb ORDER BY id;
CREATE TABLE diff_json_mut_scalar (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_mut_scalar VALUES (5, '1');
SELECT id FROM diff_json_mut_scalar WHERE doc || '2'::jsonb = '[1, 2]'::jsonb ORDER BY id;
