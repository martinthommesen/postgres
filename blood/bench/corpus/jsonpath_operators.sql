CREATE TABLE diff_jsonpath (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_jsonpath VALUES
  (1, '{"a":1,"b":[10,20],"c":{"d":"x"}}'),
  (2, '{"a":2,"b":[]}'),
  (3, 'null'),
  (4, NULL);
SELECT id FROM diff_jsonpath WHERE doc @? '$.a' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$.missing' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$.b[0]' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$.b[5]' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$.b[*]' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$.c.d' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @@ '$.b[*] > 15' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @@ '$.a == 2' ORDER BY id;
SELECT id FROM diff_jsonpath WHERE doc @? '$' ORDER BY id;
