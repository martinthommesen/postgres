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
CREATE TABLE diff_jsonpath_filter (id integer PRIMARY KEY, doc jsonb);
INSERT INTO diff_jsonpath_filter VALUES
  (1, '{"items":[{"name":"apple","price":5},{"name":"banana","price":15},{"name":"cherry","price":25}]}'),
  (2, '{"items":[{"name":"date","price":20}]}'),
  (3, '{"items":[]}'),
  (4, NULL);
SELECT id FROM diff_jsonpath_filter WHERE doc @? '$.items[*] ? (@.price > 10)' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*] ? (@.price > 10).name == "banana"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*] ? (@.price > 10 && @.name == "cherry").name == "cherry"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*] ? (@.price < 10 || @.name == "date").name == "date"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*] ? (!(@.price > 10)).name == "apple"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @? '$.items[*] ? (@.price > 10 && @.price < 30)' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @? '$.items[*] ? (@.price > 10).name' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[last].name == "cherry"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[last-1].name == "banana"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @? '$.*' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @? '$.items[*].*' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items.size() == 3' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*].type() == "object"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*].price.double() > 20.0' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.items[*] ? (@.price > 10).name.type() == "string"' ORDER BY id;
INSERT INTO diff_jsonpath_filter VALUES (5, '{"nums":[-5,10]}');
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.nums[*].abs() == 5' ORDER BY id;
INSERT INTO diff_jsonpath_filter VALUES (6, '{"price":1.7,"flag":true,"num":"123"}');
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.floor() == 1' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.ceiling() == 2' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.flag.boolean() == true' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.num.number() == 123' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.string() == "1.7"' ORDER BY id;
INSERT INTO diff_jsonpath_filter VALUES (7, '{"name":"banana"}');
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name starts with "ban"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name starts with "nan"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "^ban"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "nan"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "NAN"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "NAN" flag "i"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "b.*a"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.name like_regex "[a-c]+"' ORDER BY id;
INSERT INTO diff_jsonpath_filter VALUES (8, '{"whole":1}');
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.whole.integer() == 1' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.whole.bigint() == 1' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.integer() == 1' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.decimal() == 1.7' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.price.decimal() == 1' ORDER BY id;
INSERT INTO diff_jsonpath_filter VALUES (9, '{"word":"hotdog","code":"abc123"}');
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.word like_regex "cat|dog"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.word like_regex "cat|bird"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.code like_regex "\\d+"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.word like_regex "\\d+"' ORDER BY id;
SELECT id FROM diff_jsonpath_filter WHERE doc @@ '$.word like_regex "\\w+"' ORDER BY id;
