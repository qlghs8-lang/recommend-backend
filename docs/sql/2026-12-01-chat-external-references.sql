-- Apply only to the intended MySQL schema, after checking whether the nullable column already exists.
-- Existing rows stay NULL; do not reconstruct references from message text or URLs.
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH FROM information_schema.columns
WHERE table_schema = DATABASE() AND table_name = 'chat_messages' AND column_name = 'external_references';

-- Skip this ALTER if the check above already returned the matching column.
ALTER TABLE chat_messages ADD COLUMN external_references VARCHAR(2000) NULL;

-- The local application currently uses ddl-auto=update and may add this field on restart.
-- Do not copy application.properties or credentials between execution copies.
