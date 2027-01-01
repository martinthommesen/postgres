CREATE TABLE diff_nm (id integer PRIMARY KEY, grp text, n numeric, i integer);
INSERT INTO diff_nm VALUES
  (1, 'a', '1.25', 2),
  (2, 'a', '2.75', 3),
  (3, 'b', '-3.50', -2),
  (4, 'b', NULL, NULL),
  (5, 'c', '0.05', 0),
  (6, 'c', '-0.05', -1),
  (7, 'd', '125.45', 10),
  (8, 'd', '123456789012345678901234567890.555', 100);
SELECT round(2), round(2,0), ceil(2), floor(2), trunc(2), trunc(2,0), sign(2), sign(-2), mod(7,3), mod(-7,3), mod(7,-3);
SELECT round(NUMERIC '2.50'), round(NUMERIC '2.50', 0), round(NUMERIC '2.50', 1), round(NUMERIC '2.50', 3), round(NUMERIC '123.45', -1), round(NUMERIC '125.45', -1), round(NUMERIC '125.45', -2);
SELECT round(NUMERIC '-2.5'), round(NUMERIC '-0.5'), round(NUMERIC '0.05', 1), round(NUMERIC '0.04', 1), round(NUMERIC '0', -1);
SELECT trunc(NUMERIC '2.50'), trunc(NUMERIC '2.50', 1), trunc(NUMERIC '2.50', 3), trunc(NUMERIC '123.45', -1), trunc(NUMERIC '-123.45', -1), trunc(NUMERIC '-2.9');
SELECT ceil(NUMERIC '2.50'), ceil(NUMERIC '-2.50'), ceil(NUMERIC '2.00'), ceil(NUMERIC '-0.5'), floor(NUMERIC '2.50'), floor(NUMERIC '-2.50'), floor(NUMERIC '-2.00'), floor(NUMERIC '0.5'), sign(NUMERIC '2.50'), sign(NUMERIC '-2.50'), sign(NUMERIC '0.00');
SELECT mod(NUMERIC '7.50', NUMERIC '2.0'), mod(NUMERIC '-7.5', NUMERIC '2'), mod(NUMERIC '7.5', NUMERIC '-2'), mod(NUMERIC '7', NUMERIC '3'), mod(NUMERIC '123456789012345678901234567890.55', 7);
SELECT round(NUMERIC '123456789012345678901234567890.555', 2), trunc(NUMERIC '123456789012345678901234567890.555', 2), ceil(NUMERIC '123456789012345678901234567890.005'), floor(NUMERIC '-123456789012345678901234567890.005');
SELECT round(2.5::double precision), round(3.5::double precision), ceil(-1.2::double precision), floor(1.8::double precision), trunc(-1.9::double precision), sign(-2.5::double precision);
SELECT sum(ceil(n)), avg(round(n,0)), sum(mod(n,2)), sum(floor(n)), sum(trunc(n)), sum(sign(n)) FROM diff_nm;
SELECT grp, sum(ceil(n)), avg(round(n,0)), sum(mod(n,2)), sum(floor(n)), sum(trunc(n)), sum(sign(n)) FROM diff_nm GROUP BY grp ORDER BY grp;
SELECT sum(ceil(n)), avg(round(n,0)), sum(mod(n,2)) FROM diff_nm WHERE id > 99;
SELECT sum(ceil(n)), avg(round(n,0)), sum(mod(n,2)) FROM diff_nm WHERE id IN (4, 6);
SELECT sum(n + NULL), sum(NULL + n), count(*) + NULL, sum(ceil(n) + NULL) FROM diff_nm;
SELECT sum(n + NULL), sum(NULL + n), count(*) + NULL, sum(ceil(n) + NULL) FROM diff_nm WHERE id > 99;
SELECT grp, sum(n + NULL), count(*) + NULL FROM diff_nm GROUP BY grp ORDER BY grp;
SELECT grp, n, floor(n), trunc(n), sign(n), ceil(n), round(n,0), mod(n,2) FROM diff_nm WHERE n IS NOT NULL GROUP BY grp, n ORDER BY grp, n;
SELECT i, round(i), round(i,0), ceil(i), floor(i), trunc(i), trunc(i,0), sign(i), mod(i,3) FROM diff_nm WHERE i IS NOT NULL GROUP BY i ORDER BY i;
SELECT id, round(n), round(n,0), ceil(n), floor(n), trunc(n), sign(n), mod(n,2) FROM diff_nm ORDER BY id;
SELECT id, round(i), round(i,0), ceil(i), floor(i), trunc(i), sign(i), mod(i,3) FROM diff_nm ORDER BY id;
