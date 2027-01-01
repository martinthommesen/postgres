SELECT 'NaN'::float8 / 0.0, 'NaN'::float8 / '-0'::float8, 'NaN'::float8 * 0.0, 'NaN'::float8 + 1.0, 'NaN'::float8 / 'NaN'::float8;
SELECT 'Infinity'::float8 + 1.0, '-Infinity'::float8 - 1.0, 'Infinity'::float8 * 2.0, 'Infinity'::float8 / 2.0, 'Infinity'::float8 + '-Infinity'::float8, 'Infinity'::float8 - 'Infinity'::float8, 1.0 / 'Infinity'::float8, 0.0 / 'Infinity'::float8;
SELECT 'Infinity'::float8 / 'Infinity'::float8, 'Infinity'::float8 * 0.0, '-Infinity'::float8 * 0.0, '-0'::float8 + '-0'::float8, '-0'::float8 + 0.0;
CREATE TABLE diff_float_arith (id integer PRIMARY KEY, grp text, v double precision);
INSERT INTO diff_float_arith VALUES (1,'negzero','-0'), (2,'negzero2','-0'), (3,'negzero2','-0'), (4,'cancel',1e308), (5,'cancel',-1e308), (6,'infs','Infinity'), (7,'infs','-Infinity'), (8,'inf','Infinity'), (9,'inf',1e308), (10,'nan','NaN'), (11,'nan',1.0), (12,'empty',NULL);
SELECT grp, sum(v) FROM diff_float_arith GROUP BY grp ORDER BY grp;
SELECT grp, avg(v) FROM diff_float_arith WHERE grp <> 'cancel' GROUP BY grp ORDER BY grp;
