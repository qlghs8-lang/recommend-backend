-- For manually managed schemas. Existing chat messages can keep NULL.
ALTER TABLE chat_messages ADD COLUMN franchise_context LONGTEXT NULL;
