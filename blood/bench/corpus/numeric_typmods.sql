CREATE TABLE diff_typmods (id integer PRIMARY KEY, n numeric(5,2), p numeric(4), d numeric(4,2) DEFAULT '1.239');
INSERT INTO diff_typmods (id, n, p) VALUES
  (1, '12.3', '12.5'),
  (2, '12.345', '12.4'),
  (3, '-0.005', '-12.5'),
  (4, NULL, NULL);
SELECT id, n, p, d FROM diff_typmods ORDER BY id;
UPDATE diff_typmods SET n = '12.999' WHERE id = 1;
SELECT id, n FROM diff_typmods WHERE id = 1;
SELECT '12.345'::numeric(5,2), '12.5'::numeric(4), '-0.005'::numeric(5,2);
CREATE TABLE diff_copy_typmods (n numeric(5,2));
INSERT INTO diff_copy_typmods VALUES ('1.239'), ('-0.005'), (NULL);
COPY diff_copy_typmods TO STDOUT;
