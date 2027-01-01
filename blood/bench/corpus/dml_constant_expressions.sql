SELECT pg_backend_pid() > 0;
SELECT 1 + 2 = 3, 1 = 2, upper('abc') = 'ABC', NULL IS NULL, 2 BETWEEN 1 AND 3, 'abc' LIKE 'a%';
SELECT true AND NOT false, false OR NULL, 2 IN (1, 2, 3);
SELECT length('hello') > 3, abs(-5) = 5;
SELECT 1 < 2 AND 2 <= 2 AND 3 > 2 AND 3 >= 3 AND 1 <> 2;
