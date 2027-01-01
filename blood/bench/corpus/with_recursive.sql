WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM nums WHERE n < 5) SELECT n FROM nums ORDER BY n;
WITH RECURSIVE nums(n) AS (SELECT 1 UNION SELECT n + 1 FROM nums WHERE n < 4) SELECT count(*), sum(n) FROM nums;
CREATE TABLE diff_edges (parent integer, child integer);
INSERT INTO diff_edges VALUES (1,2),(2,3),(3,4);
WITH RECURSIVE reach(node) AS (SELECT 1 UNION ALL SELECT e.child FROM diff_edges e JOIN reach r ON e.parent = r.node) SELECT node FROM reach ORDER BY node;
