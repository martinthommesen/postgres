CREATE TABLE diff_retx (id integer PRIMARY KEY, n integer, label text);
INSERT INTO diff_retx VALUES (1,10,'a'),(2,20,'b') RETURNING id, n + 1 AS next_n, upper(label) AS up, n * 2 AS doubled;
UPDATE diff_retx SET n = n + 5 WHERE id = 1 RETURNING id, n, n - 10 AS delta, label || '!' AS tagged;
DELETE FROM diff_retx WHERE id = 2 RETURNING id, n + 1 AS next_n, upper(label) AS up;
INSERT INTO diff_retx VALUES (1,100,'c') ON CONFLICT (id) DO UPDATE SET n = excluded.n RETURNING id, n * 2 AS doubled;
