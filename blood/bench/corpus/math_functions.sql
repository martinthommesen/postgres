SELECT round(1.7), round(1.234,2), ceil(1.2), ceiling(-1.2), floor(1.8), trunc(1.9), sqrt(9), power(2,3), mod(7,3), sign(-5), ln(1), log10(100), exp(0);
CREATE TABLE diff_math (id integer PRIMARY KEY, v integer, f double precision);
INSERT INTO diff_math VALUES (1,10,2.5),(2,0,9.0),(3,9,4.0),(4,16,2.0);
SELECT id, sqrt(v), power(f,2), mod(v,3), sign(v), round(f) FROM diff_math ORDER BY id;
SELECT id FROM diff_math WHERE sqrt(v) = 3 ORDER BY id;
SELECT id FROM diff_math WHERE power(f,2) = 4 ORDER BY id;
