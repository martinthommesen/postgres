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
