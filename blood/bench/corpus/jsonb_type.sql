CREATE TABLE diff_jsonb (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_jsonb VALUES
  (1, '{"b": 2, "a": 1}'),
  (2, JSONB '{"aa": 1, "b": 2, "c": 3, "A": 4}'),
  (3, '{"a": 1, "a": 2}'),
  (4, ' { "a" : [1, 2, true, null] } '),
  (5, '"\u0041\n"'),
  (6, '1e2'),
  (7, '-0'),
  (8, 'true'),
  (9, '{"a": "x", "a": "y"}'),
  (10, '[3, 1, 2]');
SELECT id, doc FROM diff_jsonb ORDER BY id;
SELECT id FROM diff_jsonb WHERE doc = JSONB '{"b":2,"a":1}' ORDER BY id;
SELECT JSONB '{"b": 2, "a": 1}';
CREATE TABLE diff_copy_jsonb (doc jsonb);
INSERT INTO diff_copy_jsonb VALUES ('{"b":2,"a":1}'), (NULL), ('[1,2]');
COPY diff_copy_jsonb TO STDOUT;
