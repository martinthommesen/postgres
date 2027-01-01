CREATE TABLE diff_ad (id integer PRIMARY KEY, v text, n integer);
INSERT INTO diff_ad VALUES (1,'a',10),(2,'b',20);
ALTER TABLE diff_ad DROP COLUMN n;
SELECT * FROM diff_ad ORDER BY id;
INSERT INTO diff_ad VALUES (3,'c');
SELECT * FROM diff_ad ORDER BY id;
ALTER TABLE diff_ad RENAME TO diff_ad2;
SELECT * FROM diff_ad2 ORDER BY id;
