-- Allow the UNSCANNED document state used by the development-only antivirus
-- scan bypass (ITOMS_DOCUMENT_ANTIVIRUS_SCAN=false). Widening-only ENUM
-- changes: existing PENDING/CLEAN/INFECTED/ERROR rows keep their values and
-- this migration is safe to repeat.
ALTER TABLE managed_files
    MODIFY COLUMN scan_status ENUM('PENDING','CLEAN','INFECTED','ERROR','UNSCANNED') NOT NULL DEFAULT 'PENDING';
ALTER TABLE managed_file_versions
    MODIFY COLUMN scan_status ENUM('PENDING','CLEAN','INFECTED','ERROR','UNSCANNED') NOT NULL DEFAULT 'PENDING';
ALTER TABLE file_scan_events
    MODIFY COLUMN scan_result ENUM('CLEAN','INFECTED','ERROR','UNSCANNED') NOT NULL;
