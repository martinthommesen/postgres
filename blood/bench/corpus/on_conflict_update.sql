CREATE TABLE diff_oc (id integer PRIMARY KEY, v text, n integer DEFAULT 5);
INSERT INTO diff_oc (id, v) VALUES (1, 'a') ON CONFLICT (id) DO UPDATE SET v = 'b' RETURNING *;
INSERT INTO diff_oc (id, v) VALUES (1, 'c') ON CONFLICT (id) DO UPDATE SET v = excluded.v RETURNING *;
INSERT INTO diff_oc (id, v) VALUES (1, 'd') ON CONFLICT (id) DO UPDATE SET v = 'const' RETURNING id, v;
INSERT INTO diff_oc (id, v) VALUES (2, 'x'), (3, 'y') ON CONFLICT (id) DO UPDATE SET v = excluded.v RETURNING id, v;
INSERT INTO diff_oc (id, v) VALUES (2, 'z') ON CONFLICT (id) DO UPDATE SET v = excluded.v RETURNING id, v;
SELECT * FROM diff_oc ORDER BY id;
