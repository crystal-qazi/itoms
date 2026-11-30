-- Give notification_outbox.available_at UTC semantics independent of the
-- MySQL session timezone; the claim worker compares it against UTC_TIMESTAMP().
-- Only the column default changes: stored values in queued, pending, and
-- scheduled-retry rows are preserved untouched.
ALTER TABLE notification_outbox
    MODIFY COLUMN available_at DATETIME NOT NULL DEFAULT (UTC_TIMESTAMP());
