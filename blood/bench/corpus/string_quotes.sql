SELECT quote_ident('abc'), quote_ident('a b'), quote_ident('a"b'), quote_literal('O''Brien'), quote_nullable(NULL), quote_nullable('x'), translate('hello','el','ip'), translate('abc','ac','x');
CREATE TABLE diff_qstr (id integer PRIMARY KEY, name text);
INSERT INTO diff_qstr VALUES (1,'a b'),(2,NULL);
SELECT id, quote_ident(name), quote_nullable(name), translate(name,'aeiou','') FROM diff_qstr ORDER BY id;
