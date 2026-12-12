-- Add is_paused to incident_sla_policies so escalations can skip paused SLA types.
ALTER TABLE incident_sla_policies
  ADD COLUMN is_paused BOOLEAN NOT NULL DEFAULT FALSE;
