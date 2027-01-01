CREATE TABLE tp (a int, b text) PARTITION BY RANGE (a);
CREATE TABLE tp1 PARTITION OF tp FOR VALUES FROM (1) TO (10);
CREATE TABLE tp2 PARTITION OF tp FOR VALUES FROM (10) TO (20);
INSERT INTO tp VALUES (1,'x'),(2,'y'),(12,'z');
SELECT t.tableoid::regclass, t.a, s.a FROM tp t JOIN tp s ON t.a = s.a ORDER BY t.a;
SELECT tableoid::regclass, count(*), sum(a) FROM tp GROUP BY tableoid ORDER BY tableoid::regclass;
CREATE TABLE ip(a int); CREATE TABLE ic(b int) INHERITS(ip); INSERT INTO ip VALUES (1); INSERT INTO ic VALUES (2,3);
SELECT p.a, c.b, p.tableoid::regclass, c.tableoid::regclass FROM ip p JOIN ic c ON p.a + 1 = c.a ORDER BY p.a;
SELECT tableoid::regclass, count(*) FROM ip GROUP BY tableoid ORDER BY tableoid::regclass;
