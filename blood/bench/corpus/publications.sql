CREATE TABLE diff_pa (id integer PRIMARY KEY, v text);
CREATE TABLE diff_pb (id integer PRIMARY KEY, v text);
CREATE PUBLICATION diff_pub_a FOR TABLE diff_pa;
CREATE PUBLICATION diff_pub_all FOR ALL TABLES;
DROP PUBLICATION diff_pub_a;
DROP PUBLICATION diff_pub_all;
