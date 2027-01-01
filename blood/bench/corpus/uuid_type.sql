SELECT 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid;
SELECT 'A0EEBC999C0B4EF8BB6D6BB9BD380A11'::uuid;
SELECT UUID '{a0ee-bc99-9c0b-4ef8-bb6d-6bb9bd380a11}';
SELECT 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid::text;
SELECT 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid = 'A0EEBC99-9C0B-4EF8-BB6D-6BB9BD380A11'::uuid;
SELECT '00000000-0000-0000-0000-000000000001'::uuid < '00000000-0000-0000-0000-000000000002'::uuid;
CREATE TABLE diff_uuid (id integer PRIMARY KEY, u uuid, label text);
INSERT INTO diff_uuid VALUES
  (1, 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'a'),
  (2, UUID '00000000-0000-0000-0000-000000000002', 'b'),
  (3, 'ffffffff-ffff-ffff-ffff-ffffffffffff', 'c'),
  (4, NULL, 'd');
SELECT id, u FROM diff_uuid ORDER BY u;
SELECT id FROM diff_uuid WHERE u >= '00000000-0000-0000-0000-000000000002'::uuid ORDER BY u;
SELECT id FROM diff_uuid WHERE u IN ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid, 'ffffffff-ffff-ffff-ffff-ffffffffffff'::uuid) ORDER BY id;
SELECT id FROM diff_uuid WHERE u IS DISTINCT FROM 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'::uuid ORDER BY id;
SELECT min(u), max(u), count(u) FROM diff_uuid;
SELECT u, count(*) FROM diff_uuid GROUP BY u ORDER BY u;
CREATE INDEX diff_uuid_idx ON diff_uuid (u);
SELECT id FROM diff_uuid WHERE u = UUID '00000000-0000-0000-0000-000000000002';
CREATE TABLE diff_copy_uuid (u uuid);
INSERT INTO diff_copy_uuid VALUES ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'), (NULL);
COPY diff_copy_uuid TO STDOUT;
