SELECT position('bar' in 'foobar'), substring('hello' from 2 for 3), substring('hello' from 3), substring('hello', 2, 2), trim(both 'x' from 'xxabcxx'), trim(leading 'x' from 'xxabc'), trim(trailing 'x' from 'abcxx'), trim('  hi  '), trim(from '  hi  '), trim('xxhixx', 'x');
CREATE TABLE diff_ss (id integer PRIMARY KEY, label text);
INSERT INTO diff_ss VALUES (1,'foobar'),(2,'  spaced  ');
SELECT id, position('bar' in label), substring(label from 1 for 3), trim(label) FROM diff_ss ORDER BY id;
SELECT id FROM diff_ss WHERE position('bar' in label) > 0 ORDER BY id;
