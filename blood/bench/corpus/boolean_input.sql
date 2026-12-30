SELECT 'true'::boolean, 'TRUE'::boolean, 'TrUe'::boolean, 't'::boolean, 'T'::boolean, 'tr'::boolean, 'tru'::boolean;
SELECT 'false'::boolean, 'FALSE'::boolean, 'f'::boolean, 'fa'::boolean, 'fal'::boolean, 'fals'::boolean;
SELECT 'yes'::boolean, 'YES'::boolean, 'y'::boolean, 'ye'::boolean, 'no'::boolean, 'NO'::boolean, 'n'::boolean;
SELECT 'on'::boolean, 'ON'::boolean, 'off'::boolean, 'OF'::boolean, 'oFf'::boolean;
SELECT '1'::boolean, '0'::boolean, '  true  '::boolean, ' NO '::boolean, ' 1 '::boolean, ' 0 '::boolean;
CREATE TABLE diff_boolin (id integer PRIMARY KEY, flag boolean);
INSERT INTO diff_boolin VALUES (1, 'yes'), (2, ' NO '), (3, 'of'), (4, '1'), (5, ' 0 '), (6, 'TrUe'), (7, 'f'), (8, 'ON'), (9, 'off'), (10, 'tru'), (11, 'Fals'), (12, NULL);
SELECT id, flag FROM diff_boolin ORDER BY id;
SELECT id FROM diff_boolin WHERE flag IS TRUE ORDER BY id;
SELECT id FROM diff_boolin WHERE flag IS FALSE ORDER BY id;
SELECT '{yes,no,of,on,1,0,TRUE,FALSE}'::boolean[];
CREATE TABLE diff_boolin_array (id int, flags boolean[]);
INSERT INTO diff_boolin_array VALUES (1, '{yes,no,of,on,1,0}'), (2, ARRAY[true, false]);
SELECT id, flags FROM diff_boolin_array ORDER BY id;
COPY diff_boolin (id, flag) TO STDOUT WITH (FORMAT csv);
CREATE TABLE diff_boolin_copy (id integer, flag boolean);
COPY diff_boolin_copy FROM STDIN WITH (FORMAT csv);
1,yes
2,no
3,OF
4,1
5," 0 "
6,TrUe
7,f
8,ON
9,off
10,tru
11,Fals
12,
\.
SELECT id, flag FROM diff_boolin_copy ORDER BY id;
