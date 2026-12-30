CREATE TABLE diff_t (id integer PRIMARY KEY, label text, v integer);
INSERT INTO diff_t VALUES
  (1, 'alpha', 10),
  (2, 'ALPINE', 20),
  (3, 'a_b', NULL),
  (4, 'axb', 30),
  (5, 'a%b', 20),
  (6, 'beta', 20),
  (7, NULL, 40);
SELECT id FROM diff_t WHERE label LIKE 'a%' ORDER BY id;
SELECT id FROM diff_t WHERE label LIKE 'a_b' ORDER BY id;
SELECT id FROM diff_t WHERE label LIKE 'a\%b' ORDER BY id;
SELECT id FROM diff_t WHERE label ILIKE 'al%' ORDER BY id;
SELECT id FROM diff_t WHERE label NOT LIKE 'a%' ORDER BY id;
SELECT id FROM diff_t WHERE id IN (2, 4, 99) ORDER BY id;
SELECT id FROM diff_t WHERE id NOT IN (2, 4) ORDER BY id;
SELECT id FROM diff_t WHERE id IN (2, NULL) ORDER BY id;
SELECT id FROM diff_t WHERE id NOT IN (2, NULL) ORDER BY id;
SELECT id FROM diff_t WHERE id BETWEEN 2 AND 4 ORDER BY id;
SELECT id FROM diff_t WHERE id NOT BETWEEN 2 AND 4 ORDER BY id;
SELECT id FROM diff_t WHERE v IS DISTINCT FROM 20 ORDER BY id;
SELECT id FROM diff_t WHERE v IS NOT DISTINCT FROM NULL ORDER BY id;
SELECT id FROM diff_t WHERE v IS DISTINCT FROM NULL ORDER BY id;
SELECT id FROM diff_t WHERE id BETWEEN 2 AND 5 AND id IN (2, 4) ORDER BY id;
SELECT DISTINCT v FROM diff_t ORDER BY v;
SELECT DISTINCT v FROM diff_t ORDER BY v LIMIT 2 OFFSET 1;
SELECT ALL id FROM diff_t WHERE id <= 3 ORDER BY id;
SELECT count(*), min(v), max(v) FROM diff_t;
SELECT v, count(*) FROM diff_t WHERE id BETWEEN 1 AND 7 GROUP BY v ORDER BY v;
SELECT v, count(*) FROM diff_t WHERE id <= 6 GROUP BY v HAVING count(*) > 1 ORDER BY v;
SELECT DISTINCT count(*) FROM diff_t GROUP BY v ORDER BY count;

CREATE TABLE diff_parent (a integer, b integer, PRIMARY KEY (a, b));
CREATE TABLE diff_child (
  id integer PRIMARY KEY,
  pa integer,
  pb integer,
  FOREIGN KEY (pa, pb) REFERENCES diff_parent (a, b) ON UPDATE CASCADE ON DELETE SET NULL
);
INSERT INTO diff_parent VALUES (1, 1), (2, 2);
INSERT INTO diff_child VALUES (10, 1, 1), (11, 2, 2);
UPDATE diff_parent SET a = 5 WHERE a = 1;
SELECT id, pa, pb FROM diff_child ORDER BY id;
DELETE FROM diff_parent WHERE a = 5;
SELECT id, pa, pb FROM diff_child ORDER BY id;

CREATE TABLE diff_dept (id integer PRIMARY KEY, name text);
CREATE TABLE diff_emp (id integer PRIMARY KEY, dept_id integer, name text);
INSERT INTO diff_dept VALUES (1, 'eng'), (2, 'ops');
INSERT INTO diff_emp VALUES (10, 1, 'ada'), (11, 1, 'bob'), (12, 2, 'cy'), (13, NULL, 'dee');
SELECT d.name, e.name FROM diff_dept AS d JOIN diff_emp AS e ON d.id = e.dept_id ORDER BY e.id;
SELECT d.name, e.name FROM diff_dept AS d LEFT JOIN diff_emp AS e ON d.id = e.dept_id ORDER BY e.id;
SELECT count(*), sum(dept_id) FROM diff_emp WHERE dept_id IN (1, 2);
