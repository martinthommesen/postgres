CREATE TABLE diff_csv (id integer PRIMARY KEY, label text);
INSERT INTO diff_csv VALUES (1,'a,b'),(2,'a"b'),(3,''),(4,NULL),(5,'line');
COPY diff_csv TO STDOUT WITH (FORMAT csv, HEADER true);
COPY diff_csv TO STDOUT CSV HEADER;
COPY diff_csv (id, label) TO STDOUT WITH (FORMAT csv);
CREATE TABLE diff_csv_in (id integer, label text);
COPY diff_csv_in FROM STDIN WITH (FORMAT csv, HEADER true);
id,label
1,"a,b"
2,"x""y"
3,
\.
SELECT id, label FROM diff_csv_in ORDER BY id;
