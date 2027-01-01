CREATE TABLE diff_json (id integer PRIMARY KEY, doc json);
INSERT INTO diff_json VALUES
  (1, '{"a": 1, "b": [true, null, "x"]}'),
  (2, JSON ' [1, 2, 3] '),
  (3, '"hello"'),
  (4, 'null'),
  (5, '123.45e-2'),
  (6, '{"nested":{"k":"v\n"}}');
SELECT id, doc FROM diff_json ORDER BY id;
SELECT JSON '{"x": [1, 2]}';
CREATE TABLE diff_copy_json (doc json);
INSERT INTO diff_copy_json VALUES ('{"a": 1}'), (NULL), ('[1, 2]');
COPY diff_copy_json TO STDOUT;
