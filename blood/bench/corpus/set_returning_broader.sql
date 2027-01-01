CREATE TABLE diff_srf_words (id integer PRIMARY KEY, s text, doc jsonb);
INSERT INTO diff_srf_words VALUES
  (1, 'a,b', '{"items":[1,2,3]}'),
  (2, 'c,d', '{"items":[10,20]}');
SELECT * FROM string_to_table('a,b,c', ',');
SELECT * FROM string_to_table('a,,b', ',', '');
SELECT * FROM regexp_split_to_table('a1b22c', '[0-9]+');
SELECT * FROM regexp_matches('foobarbequebar', 'bar', 'g');
SELECT * FROM regexp_matches('foobarbequebar', '(bar)(beque)');
SELECT * FROM generate_subscripts(ARRAY['a','b','c'], 1);
SELECT * FROM generate_subscripts('[0:2]={10,20,30}'::int[], 1, true);
SELECT * FROM jsonb_path_query_tz('{"a":[1,2,3]}'::jsonb, '$.a[*]') AS p(v) ORDER BY v;
SELECT * FROM jsonb_path_query('{"a":[1,2,3]}'::jsonb, '$.a[*] ? (@ >= $min)', '{"min":2}'::jsonb);
SELECT id, jsonb_path_query_first(doc, '$.items[*]') FROM diff_srf_words ORDER BY id;
SELECT id, jsonb_path_query_first(doc, '$.items[*] ? (@ >= $min)', '{"min":2}'::jsonb) FROM diff_srf_words ORDER BY id;
SELECT w.id, t.v FROM diff_srf_words AS w JOIN string_to_table(w.s, ',') AS t(v) ON true ORDER BY w.id;
SELECT w.id, t.v FROM diff_srf_words AS w CROSS JOIN regexp_split_to_table(w.s, ',') AS t(v) ORDER BY w.id;
SELECT w.id, g.v FROM diff_srf_words AS w, LATERAL regexp_split_to_table(w.s, ',') AS g(v) ORDER BY w.id;
SELECT w.id, p.v FROM diff_srf_words AS w, LATERAL jsonb_path_query(w.doc, '$.items[*]') AS p(v) ORDER BY w.id;
SELECT w.id, n FROM diff_srf_words AS w CROSS JOIN generate_series(1, w.id) AS g(n) ORDER BY w.id;
