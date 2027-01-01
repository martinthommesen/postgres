CREATE TABLE diff_mixed_float_scalar (id integer PRIMARY KEY, n numeric, f double precision);
SELECT NUMERIC '0.5' + 2::float8, 2::float8 - NUMERIC '0.25', NUMERIC '0.5' * 4::float8, 6::float8 / NUMERIC '1.5';
INSERT INTO diff_mixed_float_scalar VALUES
  (1, '9007199254740993', NULL),
  (2, NULL, '9007199254740992'),
  (3, '0.1', NULL),
  (4, NULL, '0.1'),
  (5, 'NaN', NULL),
  (6, NULL, 'NaN'),
  (7, 'Infinity', NULL),
  (8, NULL, 'Infinity'),
  (9, '-Infinity', NULL),
  (10, NULL, '-Infinity'),
  (11, '2', NULL),
  (12, NULL, '1.5'),
  (13, NULL, '2.5');
SELECT count(*) FROM diff_mixed_float_scalar WHERE n = '9007199254740992'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n > '9007199254740992'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n = '0.1'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n < '0.1'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n = 'NaN'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n > 'Infinity'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n > '-Infinity'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n = 'Infinity'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n = '-Infinity'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n > '1.5'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE n < '2.5'::double precision;
SELECT count(*) FROM diff_mixed_float_scalar WHERE f = 'NaN'::numeric;
SELECT count(*) FROM diff_mixed_float_scalar WHERE f > 'NaN'::numeric;
SELECT count(*) FROM diff_mixed_float_scalar WHERE f < 'NaN'::numeric;
SELECT count(*) FROM diff_mixed_float_scalar WHERE f > '-Infinity'::numeric;
SELECT count(*) FROM (SELECT NUMERIC '0.000001' UNION SELECT '1e-6'::double precision) s;
CREATE TABLE diff_mixed_float (id integer PRIMARY KEY, n numeric, f double precision);
INSERT INTO diff_mixed_float VALUES
  (1, '1e20', '1e20'),
  (2, '0.000001', '1e-6'),
  (3, '-0', '-0'),
  (4, '0', '-0'),
  (5, 'NaN', 'NaN'),
  (6, 'Infinity', 'Infinity'),
  (7, '-Infinity', '-Infinity'),
  (8, '0.1', '0.1'),
  (9, '2.5', '2.5'),
  (10, '1', '2'),
  (11, '2', '1'),
  (12, NULL, '1'),
  (13, '1', NULL),
  (14, '-2.5', '-2.5');
SELECT id FROM diff_mixed_float WHERE n = '1e20'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = '0.000001'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = '-0'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = 'NaN'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = 'Infinity'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = '-Infinity'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = '0.1'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n = '2.5'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n < '2'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n > '2'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n >= '2'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n <= '0'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE f = '0.000001'::numeric ORDER BY id;
SELECT id FROM diff_mixed_float WHERE f = '-0'::numeric ORDER BY id;
SELECT id FROM diff_mixed_float WHERE f = 'NaN'::numeric ORDER BY id;
SELECT id FROM diff_mixed_float WHERE f < '2'::numeric ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n IS DISTINCT FROM '1e20'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n IS NOT DISTINCT FROM 'NaN'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float WHERE n BETWEEN '1'::double precision AND '2.5'::double precision ORDER BY n, id;
SELECT id FROM diff_mixed_float WHERE n IN ('0'::double precision, 'NaN'::double precision) ORDER BY id;
CREATE TABLE diff_mixed_float_cast (id integer PRIMARY KEY, f double precision);
INSERT INTO diff_mixed_float_cast VALUES
  (1, '0.000001'::numeric),
  (2, 'NaN'::numeric),
  (3, 'Infinity'::numeric),
  (4, '-Infinity'::numeric),
  (5, '-0'::numeric),
  (6, '1e20'::numeric),
  (7, '2.5'::numeric);
INSERT INTO diff_mixed_float_cast VALUES
  (8, '0.000001'::numeric::double precision),
  (9, 'NaN'::numeric::double precision),
  (10, 'Infinity'::numeric::double precision),
  (11, '-Infinity'::numeric::double precision),
  (12, '-0'::numeric::double precision),
  (13, '1e20'::numeric::double precision);
SELECT id FROM diff_mixed_float_cast WHERE f = '0.000001'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = 'NaN'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = 'Infinity'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = '-Infinity'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = '0'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = '1e20'::double precision ORDER BY id;
SELECT id FROM diff_mixed_float_cast WHERE f = '2.5'::double precision ORDER BY id;
