SELECT ts_headline('english', 'The quick brown fox jumps over the lazy dog', to_tsquery('english', 'fox'));
SELECT ts_headline('english', 'The quick brown fox jumps over the lazy dog', to_tsquery('english', 'quick & dog'), 'StartSel=<b>, StopSel=</b>');
SELECT ts_headline('simple', 'alpha beta gamma delta', to_tsquery('simple', 'beta'), 'StartSel=[, StopSel=]');
SELECT * FROM ts_token_type('default') ORDER BY tokid;
SELECT * FROM ts_parse('default', 'foo bar 123 http://example.com');
SELECT * FROM ts_debug('english', 'The quick brown fox jumps');
SELECT * FROM ts_parse('default', 'The quick brown foxes 1-2-3 foo@bar.com <b>tag</b> &amp;');
SELECT * FROM ts_debug('english', 'The quick brown foxes 1-2-3 foo@bar.com');
SELECT * FROM ts_debug('simple', 'The Quick 123');
