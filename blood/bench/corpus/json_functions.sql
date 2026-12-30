CREATE TABLE diff_json_fns (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_fns VALUES
  (1, '{"a":1,"b":null,"c":{"d":null,"e":2},"f":[null,{"g":null,"h":3}]}'),
  (2, '[1,2,3]'),
  (3, '"x"'),
  (4, 'null'),
  (5, NULL);
SELECT id, jsonb_typeof(doc) FROM diff_json_fns ORDER BY id;
SELECT jsonb_strip_nulls(doc) FROM diff_json_fns WHERE id = 1;
SELECT id FROM diff_json_fns WHERE jsonb_typeof(doc) = 'object' ORDER BY id;
SELECT id FROM diff_json_fns WHERE jsonb_typeof(doc) = 'array' ORDER BY id;
SELECT id FROM diff_json_fns WHERE jsonb_strip_nulls(doc) = '{"a": 1, "c": {"e": 2}, "f": [null, {"h": 3}]}'::jsonb ORDER BY id;
CREATE TABLE diff_json_arr_fns (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_arr_fns VALUES (2, '[1,2,3]'), (6, '[]');
SELECT id, jsonb_array_length(doc) FROM diff_json_arr_fns ORDER BY id;
SELECT id FROM diff_json_arr_fns WHERE jsonb_array_length(doc) = 3 ORDER BY id;
CREATE TABLE diff_json_set (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_set VALUES
  (1, '{"b":2,"a":[1,2]}'),
  (2, '{"a":1}'),
  (3, '[1,2]'),
  (4, '{"a":{"b":1}}'),
  (5, '{}');
SELECT jsonb_pretty(doc) FROM diff_json_set WHERE id = 1;
SELECT jsonb_pretty(doc) FROM diff_json_set WHERE id = 5;
SELECT jsonb_set(doc, '{a}', '2'::jsonb) FROM diff_json_set WHERE id = 2;
SELECT jsonb_set(doc, '{b}', '2'::jsonb) FROM diff_json_set WHERE id = 2;
SELECT jsonb_set(doc, '{b}', '2'::jsonb, false) FROM diff_json_set WHERE id = 2;
SELECT jsonb_set(doc, '{a,b}', '2'::jsonb) FROM diff_json_set WHERE id = 4;
SELECT jsonb_set(doc, '{a,b}', '2'::jsonb) FROM diff_json_set WHERE id = 2;
SELECT jsonb_set(doc, '{1}', '9'::jsonb) FROM diff_json_set WHERE id = 3;
SELECT jsonb_set(doc, '{2}', '9'::jsonb) FROM diff_json_set WHERE id = 3;
SELECT jsonb_insert(doc, '{1}', '9'::jsonb) FROM diff_json_set WHERE id = 3;
SELECT jsonb_insert(doc, '{1}', '9'::jsonb, true) FROM diff_json_set WHERE id = 3;
SELECT jsonb_insert(doc, '{b}', '2'::jsonb) FROM diff_json_set WHERE id = 2;
CREATE TABLE diff_json_set_obj (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_json_set_obj VALUES (2, '{"a":1}'), (4, '{"a":{"b":1}}');
SELECT id FROM diff_json_set_obj WHERE jsonb_set(doc, '{a}', '2'::jsonb) = '{"a": 2}'::jsonb ORDER BY id;
