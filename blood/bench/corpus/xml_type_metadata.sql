SELECT typname, typtype, typcategory, typlen, typalign, typstorage, typarray FROM pg_type WHERE typname IN ('xml', '_xml') ORDER BY typname;
SELECT format_type(142, -1), format_type(143, -1);
