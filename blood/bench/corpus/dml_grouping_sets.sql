CREATE TABLE diff_gs (a int, b int, v int);
INSERT INTO diff_gs VALUES (1, 10, 1), (1, 20, 2), (2, 10, 3), (2, NULL, 4), (NULL, 10, 5);
SELECT a, b, grouping(a), grouping(b), grouping(a, b), sum(v), count(*) FROM diff_gs
GROUP BY GROUPING SETS ((a, b), (a), ()) ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT a, b, sum(v) FROM diff_gs GROUP BY ROLLUP (a, b) ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT a, b, sum(v) FROM diff_gs GROUP BY CUBE (a, b) ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT sum(v), count(*) FROM diff_gs GROUP BY ();
SELECT a, b, sum(v) FROM diff_gs GROUP BY GROUPING SETS (a, b, ()) ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT a, b, sum(v) FROM diff_gs GROUP BY a, ROLLUP (b) ORDER BY a NULLS LAST, grouping(b), b NULLS LAST;
SELECT a, b, sum(v) FROM diff_gs GROUP BY GROUPING SETS ((a, b), (a), ()) HAVING grouping(b) = 0 ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT a, count(*) FILTER (WHERE v > 1) AS filtered, sum(v) FILTER (WHERE b IS NOT NULL) AS sum_b FROM diff_gs
GROUP BY ROLLUP (a) ORDER BY grouping(a), a NULLS LAST;
SELECT a, b, grouping(a, b), sum(v) FROM diff_gs GROUP BY ROLLUP (a, b) ORDER BY grouping(a, b), a NULLS LAST, b NULLS LAST;
SELECT a, grouping(a), sum(v), sum(sum(v)) OVER (ORDER BY grouping(a), a NULLS LAST) AS running FROM diff_gs
GROUP BY ROLLUP (a) ORDER BY grouping(a), a NULLS LAST;
SELECT a + 1, grouping(a + 1), sum(v) FROM diff_gs GROUP BY ROLLUP (a + 1) ORDER BY grouping(a + 1), a + 1 NULLS LAST;
SELECT l.a, sum(r.v) FROM diff_gs l JOIN diff_gs r ON l.a = r.a GROUP BY ROLLUP (l.a) ORDER BY grouping(l.a), l.a NULLS LAST;
SELECT a, sum(v) FROM (SELECT a, v FROM diff_gs WHERE b = 10) AS s GROUP BY GROUPING SETS ((a), ()) ORDER BY grouping(a), a NULLS LAST;
SELECT sum(v) FROM diff_gs WHERE v > 99 GROUP BY GROUPING SETS ((a), ()) ORDER BY 1 NULLS LAST;
