CREATE TABLE diff_pa (id integer PRIMARY KEY, v text);
CREATE TABLE diff_pb (id integer PRIMARY KEY, v text);
CREATE PUBLICATION diff_pub_a FOR TABLE diff_pa;
CREATE PUBLICATION diff_pub_all FOR ALL TABLES;
DROP PUBLICATION diff_pub_a;
DROP PUBLICATION diff_pub_all;
CREATE TABLE diff_pf (id integer PRIMARY KEY, name text, n integer);
CREATE PUBLICATION diff_pub_f FOR TABLE diff_pf (id, name) WHERE (n > 10);
DROP PUBLICATION diff_pub_f;
