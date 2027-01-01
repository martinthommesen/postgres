CREATE TABLE diff_ordt (id integer PRIMARY KEY, a integer, b text, c integer);
INSERT INTO diff_ordt VALUES (1,2,'x',NULL),(2,1,'y',3),(3,2,'a',1),(4,1,'z',NULL),(5,2,'b',2);
SELECT id FROM diff_ordt ORDER BY a DESC, id ASC;
SELECT id FROM diff_ordt ORDER BY c ASC NULLS FIRST, id;
SELECT id FROM diff_ordt ORDER BY c DESC NULLS LAST, id;
SELECT id AS k FROM diff_ordt ORDER BY k DESC;
SELECT id, a AS grp FROM diff_ordt ORDER BY grp ASC, id DESC;
