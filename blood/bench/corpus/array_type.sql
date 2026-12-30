CREATE TABLE diff_arrays (id integer PRIMARY KEY, nums integer[], words text[], flags boolean[], days date[]);
INSERT INTO diff_arrays VALUES
  (1, '{1,2,3}', '{"a","b c",NULL}', '{true,false,NULL}', '{2024-01-02,2023-12-31}'),
  (2, ARRAY[4,5], ARRAY['x','NULL',''], ARRAY[true], ARRAY[DATE '2024-02-29']),
  (3, '{}', '{}', '{}', '{}'),
  (4, NULL, NULL, NULL, NULL);
SELECT id, nums, words, flags, days FROM diff_arrays ORDER BY id;
SELECT id FROM diff_arrays WHERE nums = ARRAY[4,5];
SELECT id FROM diff_arrays WHERE nums > ARRAY[1,2,3] ORDER BY nums;
SELECT ARRAY[1,2,3];
SELECT ARRAY['a','b c'];
CREATE INDEX diff_arrays_nums_idx ON diff_arrays (nums);
SELECT id FROM diff_arrays WHERE nums = '{1,2,3}';
CREATE TABLE diff_copy_arrays (nums integer[], words text[]);
INSERT INTO diff_copy_arrays VALUES ('{1,2}', '{a,"b c"}'), (NULL, NULL), ('{}', '{}');
COPY diff_copy_arrays TO STDOUT;
CREATE TABLE diff_matrices (id integer PRIMARY KEY, m integer[][], t text[][]);
INSERT INTO diff_matrices VALUES
  (1, '{{1,2},{3,4}}', '{{a,b},{c,d}}'),
  (2, ARRAY[[5,6],[7,8]], ARRAY[['x','y'],['z','w']]),
  (3, '{}', '{}');
SELECT id, m, t FROM diff_matrices ORDER BY id;
SELECT ARRAY[[1,2],[3,4]];
SELECT '{{1,2},{3,4}}'::int[];
SELECT id FROM diff_matrices WHERE m = '{{1,2},{3,4}}' ORDER BY id;
SELECT id FROM diff_matrices WHERE m > '{{1,2},{3,3}}'::int[] ORDER BY m;
CREATE TABLE diff_copy_matrix (m integer[][]);
INSERT INTO diff_copy_matrix VALUES ('{{1,2},{3,4}}'), (NULL), ('{}');
COPY diff_copy_matrix TO STDOUT;
SELECT id FROM diff_arrays WHERE nums[1] = 1 ORDER BY id;
SELECT id FROM diff_arrays WHERE words[2] = 'b c' ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[2] = 2 ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[0] IS NULL ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[3] IS NULL ORDER BY id;
SELECT id FROM diff_matrices WHERE m[1][2] = 2 ORDER BY id;
SELECT id FROM diff_matrices WHERE m[1] IS NULL ORDER BY id;
SELECT id FROM diff_matrices WHERE m[2][1] = 3 ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[2:3] = ARRAY[2,3] ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[:2] = ARRAY[1,2] ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[2:] = ARRAY[2,3] ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[0:2] = ARRAY[1,2] ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[3:2] = '{}'::int[] ORDER BY id;
SELECT id FROM diff_arrays WHERE nums[6:8] = '{}'::int[] ORDER BY id;
SELECT id FROM diff_arrays WHERE words[1:2] = ARRAY['a','b c'] ORDER BY id;
SELECT id FROM diff_matrices WHERE m[1:2] = '{{1,2},{3,4}}'::int[] ORDER BY id;
SELECT id FROM diff_matrices WHERE m[1:1] = '{{1,2}}'::int[] ORDER BY id;
SELECT id, nums[1], nums[2:3], words[1] FROM diff_arrays ORDER BY id;
SELECT id, m[1][2], m[1:1] FROM diff_matrices ORDER BY id;
CREATE TABLE diff_join_a (id integer PRIMARY KEY, nums integer[]);
CREATE TABLE diff_join_b (id integer PRIMARY KEY, words text[], m integer[][]);
INSERT INTO diff_join_a VALUES (1, ARRAY[10,20,30]), (2, ARRAY[5,6]);
INSERT INTO diff_join_b VALUES (1, ARRAY['x','y'], '{{1,2},{3,4}}'), (2, ARRAY['p','q'], '{{7,8},{9,10}}');
SELECT diff_join_a.id, diff_join_a.nums[1] AS first, diff_join_b.words[2], diff_join_b.m[1][2], diff_join_a.nums[2:3] FROM diff_join_a JOIN diff_join_b ON diff_join_a.id = diff_join_b.id ORDER BY first DESC;
CREATE TABLE diff_groups (id integer PRIMARY KEY, nums integer[], label text);
INSERT INTO diff_groups VALUES (1, ARRAY[1,2,3], 'a'), (2, ARRAY[1,2,3], 'b'), (3, ARRAY[4,5], 'c'), (4, NULL, 'd'), (5, NULL, 'e');
SELECT nums[1] AS first, count(*) FROM diff_groups GROUP BY nums ORDER BY first;
SELECT nums[2:3] AS tail, count(*) FROM diff_groups GROUP BY nums ORDER BY tail;
SELECT nums[1] AS first, count(*) FROM diff_groups GROUP BY nums HAVING count(*) > 1 ORDER BY first;
CREATE TABLE diff_bounded (id integer PRIMARY KEY, a integer[], m integer[][]);
INSERT INTO diff_bounded VALUES
  (1, '[0:1]={10,20}', '[0:1][2:3]={{1,2},{3,4}}'),
  (2, '[2:3]={10,20}', '{}'),
  (3, '{10,20}', '{}'),
  (4, NULL, NULL);
SELECT id, a, m FROM diff_bounded ORDER BY id;
SELECT id FROM diff_bounded WHERE a = '[0:1]={10,20}'::int[] ORDER BY id;
SELECT id FROM diff_bounded WHERE a = '[1:2]={10,20}'::int[] ORDER BY id;
SELECT id FROM diff_bounded WHERE a[0] = 10 ORDER BY id;
SELECT id FROM diff_bounded WHERE a[2] = 10 ORDER BY id;
SELECT id FROM diff_bounded WHERE a[0] IS NULL ORDER BY id;
SELECT id FROM diff_bounded WHERE a[0:1] = '{10,20}'::int[] ORDER BY id;
SELECT id FROM diff_bounded WHERE a[2:3] = '{10,20}'::int[] ORDER BY id;
SELECT id FROM diff_bounded WHERE m[0][2] = 1 AND m[1][3] = 4 ORDER BY id;
SELECT '[0:1]={10,20}'::int[];
CREATE TABLE diff_copy_bounded (a integer[]);
INSERT INTO diff_copy_bounded VALUES ('[0:1]={10,20}'), (NULL), ('{10,20}');
COPY diff_copy_bounded TO STDOUT;
