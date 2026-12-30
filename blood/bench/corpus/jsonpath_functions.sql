CREATE TABLE diff_jp (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_jp VALUES (1,'{"a": 1, "items": [{"price": 5}, {"price": 15}]}'),(2,'{"a": 2, "items": []}'),(3,NULL);
SELECT id, jsonb_path_exists(doc, '$.a'), jsonb_path_match(doc, '$.a == 1'), jsonb_path_exists(doc, '$.missing') FROM diff_jp ORDER BY id;
SELECT id FROM diff_jp WHERE jsonb_path_exists(doc, '$.items[*] ? (@.price > 10)') ORDER BY id;
SELECT id FROM diff_jp WHERE jsonb_path_match(doc, '$.a == 2') ORDER BY id;
SELECT jsonb_path_exists('{"a":1}'::jsonb, '$.a'), jsonb_path_match('{"a":1}'::jsonb, '$.a == 1');
