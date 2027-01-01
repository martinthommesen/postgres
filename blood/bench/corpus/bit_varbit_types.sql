SELECT B'101', B'101'::bit(5), '10101'::bit(3), '101'::varbit(2), '101'::varbit(5), X'1F';
SELECT '10101'::bit(5)::varbit, '101'::varbit::bit(5), B'101'::text;
SELECT B'101'::bit(3) & B'110'::bit(3), B'101'::bit(3) | B'110'::bit(3), B'101'::bit(3) # B'110'::bit(3), ~B'101'::bit(3);
SELECT B'101'::bit(3) << 1, B'101'::bit(3) >> 1, B'10'::varbit || B'01'::varbit, B'101'::bit(3) << -1;
SELECT B'101'::int, 5::bit(4), (-1)::bit(4), 5::bit(8), 5::bit;
SELECT B'111'::int, B'1111'::int, B'11111111111111111111111111111111'::int, B'1111111111111111111111111111111111111111111111111111111111111111'::bigint;
SELECT length(B'101'), bit_length(B'101'), octet_length(B'10101'), get_bit(B'10101', 1), set_bit(B'10101', 1, 1);
SELECT B'10'::bit(2) = '10'::varbit, B'10'::bit(2) < B'11'::bit(2), '10'::varbit < '100'::varbit;
CREATE TABLE diff_bit (id integer PRIMARY KEY, b bit(4), v varbit(8));
INSERT INTO diff_bit VALUES
  (1, B'1010', B'101'),
  (2, '0001', '111111'),
  (3, '1111', ''),
  (4, NULL, NULL);
SELECT id, b, v FROM diff_bit ORDER BY b;
SELECT id FROM diff_bit WHERE b >= B'1010' ORDER BY id;
SELECT count(b) FROM diff_bit;
SELECT b, count(*) FROM diff_bit GROUP BY b ORDER BY b;
CREATE INDEX diff_bit_idx ON diff_bit (b);
SELECT id FROM diff_bit WHERE b = B'1010';
CREATE TABLE diff_copy_bit (b bit(4), v varbit(8));
INSERT INTO diff_copy_bit VALUES (B'1010', B'101'), (NULL, '11');
COPY diff_copy_bit TO STDOUT;
