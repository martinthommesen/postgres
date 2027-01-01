CREATE TABLE diff_copy_escapes (id integer, label text);
COPY diff_copy_escapes FROM STDIN;
1	\101\102\103
2	\10\1
3	\x41\x4\x
4	\x4Z
5	\x414
6	\x4a\x4A
7	a\	b
8	a\\b
9	\N
10	\\N
11	\116ULL
12	\b\f\n\r\t\v
13	line1\
line2
14	trail\
\.
SELECT id, label FROM diff_copy_escapes ORDER BY id;
CREATE TABLE diff_copy_escapes_delim (id integer, label text);
COPY diff_copy_escapes_delim FROM STDIN WITH (DELIMITER '|');
1|a\|b
2|a\\
3|a\\\|b
4|\N
5|\\N
6|NULL
\.
SELECT id, label FROM diff_copy_escapes_delim ORDER BY id;
CREATE TABLE diff_copy_escapes_null (id integer, label text);
COPY diff_copy_escapes_null FROM STDIN WITH (NULL 'NULL');
1	NULL
2	\116ULL
3	\\N
4	\N
\.
SELECT id, label FROM diff_copy_escapes_null ORDER BY id;
CREATE TABLE diff_copy_escapes_split (a text, b text, c text);
COPY diff_copy_escapes_split FROM STDIN WITH (DELIMITER '|');
1|x\\|y
\.
SELECT a, b, c FROM diff_copy_escapes_split;
