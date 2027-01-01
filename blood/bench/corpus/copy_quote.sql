CREATE TABLE diff_copy_quote (id integer PRIMARY KEY, label text);
INSERT INTO diff_copy_quote VALUES (1,'a,b'),(2,'a''b'),(3,'a\b'),(4,''),(5,NULL),(6,'plain');
COPY diff_copy_quote TO STDOUT WITH (FORMAT csv, HEADER true, QUOTE '''', ESCAPE '\');
COPY diff_copy_quote TO STDOUT CSV QUOTE '''' ESCAPE '\';
COPY diff_copy_quote TO STDOUT WITH (FORMAT csv, QUOTE '''');
CREATE TABLE diff_copy_quote_opts (id integer, label text);
INSERT INTO diff_copy_quote_opts VALUES (1,'a;b'),(2,'a''b'),(3,'NULL'),(4,NULL),(5,'a\b'),(6,'');
COPY diff_copy_quote_opts TO STDOUT WITH (FORMAT csv, HEADER true, DELIMITER ';', QUOTE '''', ESCAPE '\', NULL 'NULL');
CREATE TABLE diff_copy_quote_in (id integer, label text);
COPY diff_copy_quote_in FROM STDIN WITH (FORMAT csv, HEADER true, QUOTE '''', ESCAPE '\');
id,label
1,'a,b'
2,'a\'b'
3,'a\b'
4,''
5,
6,'line1
line2'
\.
SELECT id, label FROM diff_copy_quote_in ORDER BY id;
CREATE TABLE diff_copy_quote_opts_in (id integer, label text);
COPY diff_copy_quote_opts_in FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER ';', QUOTE '''', ESCAPE '\', NULL 'NULL');
id;label
1;'a;b'
2;'a\'b'
3;'NULL'
4;NULL
5;a\b
6;
\.
SELECT id, label FROM diff_copy_quote_opts_in ORDER BY id;
CREATE TABLE diff_copy_quote_default_escape (id integer, label text);
COPY diff_copy_quote_default_escape FROM STDIN WITH (FORMAT csv, HEADER true, QUOTE '''');
id,label
1,'a''b'
2,'a,b'
\.
SELECT id, label FROM diff_copy_quote_default_escape ORDER BY id;
