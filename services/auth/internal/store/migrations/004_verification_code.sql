-- The six-digit code shipped with a purpose the first migration's rule does not
-- know, so every insert was refused, and the handler returned before it mailed
-- anything: from that day no new account could be confirmed, by code or by link.
--
-- Idempotent like everything before it: this file runs again on every boot.
ALTER TABLE tokens DROP CONSTRAINT IF EXISTS tokens_purpose_check;
ALTER TABLE tokens ADD CONSTRAINT tokens_purpose_check
    CHECK (purpose IN ('verify_email', 'verify_email_code', 'reset_password'));
