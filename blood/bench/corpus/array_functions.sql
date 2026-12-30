CREATE TABLE diff_array_fns (id integer PRIMARY KEY, a integer[], m integer[][]);
INSERT INTO diff_array_fns VALUES
  (1, '{10,20,30}', '{{1,2},{3,4}}'),
  (2, '[0:1]={10,20}', '[0:1][2:3]={{1,2},{3,4}}'),
  (3, '{}', '{}'),
  (4, NULL, NULL);
SELECT id, array_dims(a) AS dims, array_lower(a,1), array_upper(a,1), array_length(a,1), array_ndims(a), cardinality(a) FROM diff_array_fns ORDER BY id;
SELECT array_dims(m), array_lower(m,1), array_lower(m,2), array_upper(m,2), array_length(m,2), array_ndims(m), cardinality(m) FROM diff_array_fns WHERE id = 2;
SELECT id FROM diff_array_fns WHERE array_length(a,1) = 3 ORDER BY id;
SELECT id FROM diff_array_fns WHERE array_lower(a,1) = 0 ORDER BY id;
SELECT id FROM diff_array_fns WHERE cardinality(a) = 0 ORDER BY id;
SELECT id FROM diff_array_fns WHERE array_ndims(m) = 2 ORDER BY id;
SELECT id FROM diff_array_fns WHERE array_upper(a,1) = 1 ORDER BY id;
CREATE TABLE diff_array_ops (id integer PRIMARY KEY, a integer[]);
INSERT INTO diff_array_ops VALUES
  (1, '{10,20,30}'),
  (2, '[0:1]={10,20}'),
  (3, '{}'),
  (4, NULL);
SELECT id, array_append(a, 99), array_cat(a, '{7,8}'::int[]), array_to_string(a, ','), array_to_string(a, ',', '*'), array_position(a, 20), array_remove(a, 10), array_replace(a, 10, 99) FROM diff_array_ops ORDER BY id;
SELECT id FROM diff_array_ops WHERE array_position(a, 20) = 2 ORDER BY id;
SELECT id FROM diff_array_ops WHERE array_position(a, 20) = 1 ORDER BY id;
SELECT id FROM diff_array_ops WHERE array_to_string(a, ',') = '10,20' ORDER BY id;
SELECT id FROM diff_array_ops WHERE array_remove(a, 10) = '[0:0]={20}'::int[] ORDER BY id;
SELECT id FROM diff_array_ops WHERE array_cat(a, '{7,8}'::int[]) = '[0:3]={10,20,7,8}'::int[] ORDER BY id;
