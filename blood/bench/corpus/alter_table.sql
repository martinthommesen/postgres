CREATE TABLE diff_alt (id integer PRIMARY KEY, v text);
INSERT INTO diff_alt VALUES (1,'a'),(2,'b');
ALTER TABLE diff_alt ADD COLUMN n integer DEFAULT 7;
SELECT * FROM diff_alt ORDER BY id;
ALTER TABLE diff_alt ADD COLUMN extra text;
SELECT * FROM diff_alt ORDER BY id;
INSERT INTO diff_alt (id, v) VALUES (3,'c');
SELECT * FROM diff_alt ORDER BY id;
