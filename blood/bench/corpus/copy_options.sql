CREATE TABLE diff_copy_opts (id integer PRIMARY KEY, label text);
INSERT INTO diff_copy_opts VALUES (1,'a;b'),(2,NULL),(3,''),(4,'a,b');
COPY diff_copy_opts TO STDOUT WITH (FORMAT csv, DELIMITER ';', NULL 'NULL', HEADER true);
COPY diff_copy_opts TO STDOUT WITH (DELIMITER '|', NULL 'NULL');
CREATE TABLE diff_copy_opts_in (id integer, label text);
COPY diff_copy_opts_in FROM STDIN WITH (FORMAT csv, DELIMITER ';', NULL 'NULL', HEADER true);
id;label
1;"a;b"
2;NULL
3;""
4;a,b
\.
SELECT id, label FROM diff_copy_opts_in ORDER BY id;
