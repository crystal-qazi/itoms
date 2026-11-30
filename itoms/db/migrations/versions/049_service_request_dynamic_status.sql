-- Permit module-configured Service Request status keys instead of a fixed ENUM.
-- Existing OPEN/IN_PROGRESS/ON_HOLD/COMPLETED/CANCELLED values remain unchanged.
ALTER TABLE service_requests
    MODIFY COLUMN status VARCHAR(40) NOT NULL DEFAULT 'OPEN';
