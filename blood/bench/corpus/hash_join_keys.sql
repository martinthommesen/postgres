CREATE TABLE diff_hj_l (id integer, v integer);
CREATE TABLE diff_hj_r (id integer, w integer);
INSERT INTO diff_hj_l VALUES (1,10),(2,20),(3,30),(4,NULL);
INSERT INTO diff_hj_r VALUES (1,100),(1,101),(2,200),(NULL,300);
SELECT diff_hj_l.id, diff_hj_r.w FROM diff_hj_l JOIN diff_hj_r ON diff_hj_l.id = diff_hj_r.id ORDER BY diff_hj_l.id;
SELECT diff_hj_l.id, diff_hj_r.w FROM diff_hj_l LEFT JOIN diff_hj_r ON diff_hj_l.id = diff_hj_r.id ORDER BY diff_hj_l.id;
