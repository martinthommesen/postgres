CREATE TABLE diff_ca (id integer PRIMARY KEY, grp text, i integer, big bigint, f double precision, b boolean, t text, j json, jb jsonb);
INSERT INTO diff_ca VALUES
  (1,'a',1,10,1.5,true,'alpha','{"b": 2, "a": 1}','{"b": 2, "a": 1}'),
  (2,'a',NULL,NULL,NULL,NULL,NULL,NULL,NULL),
  (3,'a',3,30,2.5,false,'a"b\c','[1, 2]','[1, 2]'),
  (4,'b',4,-4,-1.25,true,'',NULL,'null'),
  (5,'b',5,NULL,0.0,false,'NULL','{"k": [1, 2]}','{"k": [1, 2]}'),
  (6,'c',NULL,NULL,NULL,NULL,NULL,NULL,NULL);
SELECT array_agg(i ORDER BY id), array_agg(big ORDER BY id), array_agg(f ORDER BY id), array_agg(b ORDER BY id), array_agg(t ORDER BY id) FROM diff_ca;
SELECT array_agg(i ORDER BY id) FROM diff_ca WHERE id > 99;
SELECT array_agg(i ORDER BY id) FROM diff_ca WHERE grp = 'c';
SELECT array_length(array_agg(f ORDER BY id), 1), array_agg(f ORDER BY id) FROM diff_ca;
SELECT json_agg(i ORDER BY id), jsonb_agg(i ORDER BY id) FROM diff_ca;
SELECT json_agg(b ORDER BY id), jsonb_agg(b ORDER BY id) FROM diff_ca;
SELECT json_agg(t ORDER BY id), jsonb_agg(t ORDER BY id) FROM diff_ca;
SELECT json_agg(j ORDER BY id), jsonb_agg(j ORDER BY id) FROM diff_ca;
SELECT json_agg(jb ORDER BY id), jsonb_agg(jb ORDER BY id) FROM diff_ca;
SELECT json_agg(f ORDER BY id), jsonb_agg(f ORDER BY id) FROM diff_ca;
SELECT json_agg(i ORDER BY id), jsonb_agg(i ORDER BY id) FROM diff_ca WHERE id > 99;
SELECT json_agg(i ORDER BY id), jsonb_agg(i ORDER BY id) FROM diff_ca WHERE grp = 'c';
SELECT grp, array_agg(i ORDER BY id), json_agg(i ORDER BY id), jsonb_agg(i ORDER BY id) FROM diff_ca GROUP BY grp ORDER BY grp;
SELECT grp, array_agg(t ORDER BY id), json_agg(t ORDER BY id), jsonb_agg(t ORDER BY id) FROM diff_ca GROUP BY grp ORDER BY grp;
SELECT array_agg(i ORDER BY id) FILTER (WHERE i > 1), json_agg(i ORDER BY id) FILTER (WHERE b), jsonb_agg(i ORDER BY id) FILTER (WHERE NOT b) FROM diff_ca;
SELECT grp, array_agg(i ORDER BY id) FILTER (WHERE b), jsonb_agg(i ORDER BY id) FILTER (WHERE i IS NOT NULL) FROM diff_ca GROUP BY grp ORDER BY grp;
SELECT array_agg(i ORDER BY id) FILTER (WHERE id > 99), json_agg(i ORDER BY id) FILTER (WHERE id > 99), jsonb_agg(i ORDER BY id) FILTER (WHERE id > 99) FROM diff_ca;
SELECT array_agg(DISTINCT i ORDER BY i), json_agg(DISTINCT i ORDER BY i), jsonb_agg(DISTINCT i ORDER BY i) FROM diff_ca;
SELECT array_agg(DISTINCT b ORDER BY b), json_agg(DISTINCT b ORDER BY b), jsonb_agg(DISTINCT b ORDER BY b) FROM diff_ca;
SELECT grp, array_agg(DISTINCT i ORDER BY i), jsonb_agg(DISTINCT t ORDER BY t) FROM diff_ca GROUP BY grp ORDER BY grp;
SELECT array_agg(d.i ORDER BY d.grp DESC, d.id ASC NULLS FIRST) FROM diff_ca d;
SELECT array_agg(i ORDER BY i), array_agg(i ORDER BY i DESC), array_agg(i ORDER BY i DESC NULLS LAST), array_agg(i ORDER BY i ASC NULLS FIRST) FROM diff_ca;
SELECT grp, array_agg(DISTINCT i ORDER BY i DESC NULLS LAST), json_agg(DISTINCT t ORDER BY t NULLS FIRST), jsonb_agg(DISTINCT t ORDER BY t DESC NULLS LAST) FROM diff_ca GROUP BY grp ORDER BY grp;
SELECT array_agg(i ORDER BY id) FILTER (WHERE b), json_agg(DISTINCT t ORDER BY t) FILTER (WHERE i IS NOT NULL), jsonb_agg(DISTINCT i ORDER BY i DESC) FILTER (WHERE id > 99) FROM diff_ca;
SELECT sum(i ORDER BY id), count(i ORDER BY id), min(i ORDER BY id DESC NULLS FIRST), max(i ORDER BY i), bool_and(b ORDER BY id), bit_or(i ORDER BY id), sum(DISTINCT i ORDER BY i), count(DISTINCT i ORDER BY i) FROM diff_ca;
SELECT grp, sum(i ORDER BY id DESC), count(i ORDER BY id NULLS FIRST), avg(f ORDER BY id), array_agg(t ORDER BY t NULLS FIRST) FROM diff_ca GROUP BY grp ORDER BY grp;
