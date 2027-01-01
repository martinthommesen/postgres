CREATE TABLE diff_pubx (id integer PRIMARY KEY, name text, n integer);
CREATE PUBLICATION diff_pubx_pub FOR TABLE diff_pubx (id, name) WHERE ((n > 10 AND lower(name) LIKE 'a%') OR n IS NULL OR n IN (1, 2, 3) OR (n BETWEEN 5 AND 8 AND name ILIKE '%b%') OR n IS DISTINCT FROM 0);
DROP PUBLICATION diff_pubx_pub;
CREATE PUBLICATION diff_pubx_all FOR TABLE diff_pubx WHERE (NOT (n = 1) AND (name IS NOT NULL OR n > 0));
DROP PUBLICATION diff_pubx_all;
