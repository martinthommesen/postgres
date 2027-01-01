SELECT '192.168.1.5'::inet, '192.168.1.5/24'::inet, '192.168.1.0/24'::cidr;
SELECT '::1'::inet, '2001:0db8:0000:0000:0000:0000:0000:0001'::inet, '2001:db8::/32'::cidr;
SELECT '192.168.1.5'::inet::text, '192.168.1.5/24'::inet::text, '192.168.1.5/24'::inet::cidr;
SELECT '192.168.1.5'::inet + 10, 10 + '192.168.1.5'::inet, '192.168.1.5'::inet - 10;
SELECT '192.168.1.5'::inet - '192.168.1.4'::inet;
SELECT '192.168.1.0/24'::cidr & '192.168.1.128/25'::inet;
SELECT '192.168.1.5/24'::inet | '10.0.0.1/8'::inet;
SELECT ~'192.168.1.5/24'::inet;
SELECT '192.168.1.5/24'::inet << '192.168.1.0/24'::inet, '192.168.1.0/24'::inet << '192.168.1.0/16'::inet, '192.168.1.0/24'::inet <<= '192.168.1.0/24'::inet;
SELECT '192.168.1.0/24'::inet && '192.168.1.128/25'::inet, '192.168.1.0/24'::inet && '192.168.2.0/24'::inet;
SELECT family('::1'::inet), masklen('192.168.1.5/24'::inet), host('192.168.1.5/24'::inet), hostmask('192.168.1.5/24'::inet), netmask('192.168.1.5/24'::inet);
SELECT network('192.168.1.5/24'::inet), broadcast('192.168.1.5/24'::inet), abbrev('192.168.1.5/24'::inet);
SELECT set_masklen('192.168.1.5'::inet, 24), set_masklen('192.168.1.0/24'::cidr, 16), inet_merge('192.168.1.0/24'::inet, '192.168.2.0/24'::inet), inet_same_family('::1'::inet, '10.0.0.1'::inet);
SELECT '192.168.1.5'::inet < '192.168.1.5/24'::inet, '192.168.1.5/24'::inet < '192.168.1.5'::inet, '10.0.0.1/8'::inet < '192.168.1.5/24'::inet;
CREATE TABLE diff_inet (id integer PRIMARY KEY, addr inet, net cidr);
INSERT INTO diff_inet VALUES
  (1, '192.168.1.5', '192.168.1.0/24'),
  (2, '10.0.0.1/8', '10.0.0.0/8'),
  (3, '2001:db8::1', '2001:db8::/32'),
  (4, NULL, NULL);
SELECT id, addr, net FROM diff_inet ORDER BY addr;
SELECT id FROM diff_inet WHERE addr << '192.168.0.0/16'::inet ORDER BY id;
SELECT id FROM diff_inet WHERE net >>= '10.0.0.0/8'::cidr ORDER BY id;
SELECT min(addr), max(addr), count(addr) FROM diff_inet;
SELECT addr, count(*) FROM diff_inet GROUP BY addr ORDER BY addr;
CREATE INDEX diff_inet_idx ON diff_inet (addr);
SELECT id FROM diff_inet WHERE addr = '192.168.1.5'::inet;
CREATE TABLE diff_copy_inet (addr inet);
INSERT INTO diff_copy_inet VALUES ('192.168.1.5/24'), ('::1'), (NULL);
COPY diff_copy_inet TO STDOUT;
