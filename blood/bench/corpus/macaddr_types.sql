SELECT '08:00:2b:01:02:03'::macaddr, MACADDR '08-00-2B-01-02-03', '08002b:010203'::macaddr, '0800.2b01.0203'::macaddr;
SELECT '08:00:2b:ff:fe:01:02:03'::macaddr8, MACADDR8 '08-00-2B-FF-FE-01-02-03';
SELECT '08:00:2b:01:02:03'::macaddr::macaddr8, '08:00:2b:ff:fe:01:02:03'::macaddr8::macaddr;
SELECT trunc('08:00:2b:01:02:03'::macaddr), macaddr8_set7bit('08:00:2b:01:02:03'::macaddr8);
SELECT '08:00:2b:01:02:03'::macaddr = '08:00:2b:01:02:03'::macaddr, '08:00:2b:01:02:03'::macaddr < '08:00:2b:01:02:04'::macaddr;
CREATE TABLE diff_mac (id integer PRIMARY KEY, m macaddr, m8 macaddr8);
INSERT INTO diff_mac VALUES
  (1, '08:00:2b:01:02:03', '08:00:2b:ff:fe:01:02:03'),
  (2, '00:11:22:33:44:55', '00:11:22:33:44:55:66:77'),
  (3, NULL, NULL);
SELECT id, m, m8 FROM diff_mac ORDER BY m;
SELECT id FROM diff_mac WHERE m > '00:11:22:33:44:55'::macaddr ORDER BY id;
SELECT count(m) FROM diff_mac;
SELECT m, count(*) FROM diff_mac GROUP BY m ORDER BY m;
CREATE INDEX diff_mac_idx ON diff_mac (m);
SELECT id FROM diff_mac WHERE m = '08:00:2b:01:02:03'::macaddr;
