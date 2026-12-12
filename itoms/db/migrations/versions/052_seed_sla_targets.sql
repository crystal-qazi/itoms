-- Seed default 24x7 SLA target policies so new incidents get SLA deadlines.
-- This migration is idempotent: it inserts only if a priority has no row yet.
INSERT INTO incident_sla_policies (priority, first_response_minutes, resolution_minutes, is_active)
VALUES
  ('LOW',      240, 1440, TRUE),
  ('MEDIUM',   120,  720, TRUE),
  ('HIGH',      60,  360, TRUE),
  ('CRITICAL',  30,  240, TRUE)
ON DUPLICATE KEY UPDATE
  first_response_minutes = first_response_minutes,
  resolution_minutes     = resolution_minutes;
