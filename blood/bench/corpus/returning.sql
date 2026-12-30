CREATE TABLE diff_ret (id integer PRIMARY KEY, v text, n integer DEFAULT 7);
INSERT INTO diff_ret (id, v) VALUES (1,'a') RETURNING *;
INSERT INTO diff_ret (id, v) VALUES (2,'b'),(3,'c') RETURNING id, v AS label;
UPDATE diff_ret SET v='z' WHERE id=2 RETURNING id, v, n;
DELETE FROM diff_ret WHERE id=3 RETURNING *;
DELETE FROM diff_ret WHERE id=99 RETURNING *;
UPDATE diff_ret SET v='x' WHERE id=99 RETURNING *;
SELECT * FROM diff_ret ORDER BY id;
