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
