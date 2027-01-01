SELECT * FROM jsonb_each('{"b":1,"a":"x"}'::jsonb);
SELECT * FROM jsonb_each_text('{"b":1,"a":"x"}'::jsonb) AS e(k, v);
CREATE TABLE diff_je (id integer PRIMARY KEY, v integer);
INSERT INTO diff_je VALUES (1,10),(2,20);
SELECT diff_je.id, e.key, e.value FROM diff_je JOIN jsonb_each('{"a":1}'::jsonb) AS e ON true ORDER BY diff_je.id;
