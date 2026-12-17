-- For manually managed schemas. Existing message rows can keep NULL.
ALTER TABLE chat_messages ADD COLUMN recommendation_display LONGTEXT NULL;
