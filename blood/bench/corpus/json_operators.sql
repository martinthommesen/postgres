CREATE TABLE diff_json_ops (id integer PRIMARY KEY, doc jsonb, raw json);
INSERT INTO diff_json_ops VALUES
  (1, '{"a": 1, "b": [10, 20, {"c": "x"}], "n": null}', '{"x": {"y": 5}}'),
  (2, '{"a": 2, "b": [30], "s": "hello"}', '{"x": {"y": 6}}'),
  (3, '[1, "a", {"k": "v"}]', '[1, 2]'),
  (4, NULL, NULL);
SELECT id FROM diff_json_ops WHERE doc ->> 'a' = '1' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc -> 'a' = '1'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ->> 's' = 'hello' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc #>> '{b,0}' = '10' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc #> '{b,2}' = '{"c": "x"}'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ->> 0 = '1' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ? 'a' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ? 'n' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ?| ARRAY['a','s'] ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc ?& ARRAY['a','b'] ORDER BY id;
SELECT id FROM diff_json_ops WHERE raw #>> '{x,y}' = '5' ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc @> '{"a": 1}'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc @> '{"b": [10]}'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc @> '[1]'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc @> '"a"'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc @> '[1, "a"]'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc <@ '{"a": 2, "b": [30], "s": "hello", "extra": true}'::jsonb ORDER BY id;
SELECT id FROM diff_json_ops WHERE doc <@ '{"a": 1, "b": [10, 20, {"c": "x"}], "n": null, "extra": 1}'::jsonb ORDER BY id;
