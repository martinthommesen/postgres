CREATE TABLE diff_topt (a integer, b integer, c integer);
INSERT INTO diff_topt VALUES (1,1,1),(1,1,1),(1,2,2);
SELECT DISTINCT a, b, c FROM diff_topt ORDER BY a, b LIMIT 2;
CREATE TABLE diff_topu (a integer, arr integer[]);
INSERT INTO diff_topu VALUES (1,'{}'),(2,'{7}');
SELECT a, unnest(arr) FROM diff_topu ORDER BY a, a LIMIT 1;
