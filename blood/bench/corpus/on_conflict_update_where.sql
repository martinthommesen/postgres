CREATE TABLE diff_ocx (id integer PRIMARY KEY, n integer, note text);
INSERT INTO diff_ocx VALUES (1, 10, 'a');
INSERT INTO diff_ocx VALUES (1, 5, 'b') ON CONFLICT (id) DO UPDATE SET n = diff_ocx.n + excluded.n, note = excluded.note RETURNING id, n, note;
INSERT INTO diff_ocx VALUES (1, 100, 'c') ON CONFLICT (id) DO UPDATE SET n = excluded.n, note = 'big' WHERE excluded.n > diff_ocx.n RETURNING id, n, note;
INSERT INTO diff_ocx VALUES (1, 5, 'd') ON CONFLICT (id) DO UPDATE SET n = excluded.n WHERE excluded.n > diff_ocx.n RETURNING *;
INSERT INTO diff_ocx VALUES (1, 50, 'longnote') ON CONFLICT (id) DO UPDATE SET note = upper(excluded.note) WHERE length(excluded.note) > 3 AND diff_ocx.n >= 100 RETURNING note;
SELECT id, n, note FROM diff_ocx ORDER BY id;
