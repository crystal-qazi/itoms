-- Encrypted backup history and separately configurable create/restore permissions.
CREATE TABLE IF NOT EXISTS backup_history (
    backup_history_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    related_backup_id BIGINT UNSIGNED NULL,
    backup_type ENUM('DATABASE','DOCUMENTS','FULL','AUDIT') NOT NULL,
    operation_type ENUM('BACKUP','VERIFY','RESTORE_TEST') NOT NULL,
    relative_path VARCHAR(500) NULL,
    archive_size_bytes BIGINT UNSIGNED NULL,
    sha256_checksum CHAR(64) NULL,
    status ENUM('SUCCESS','FAILURE') NOT NULL,
    target_reference VARCHAR(255) NULL,
    actor_employee_id BIGINT UNSIGNED NOT NULL,
    details JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_backup_history_created (created_at, backup_history_id),
    INDEX idx_backup_history_related (related_backup_id, operation_type),
    CONSTRAINT fk_backup_history_related FOREIGN KEY (related_backup_id)
        REFERENCES backup_history(backup_history_id),
    CONSTRAINT fk_backup_history_actor FOREIGN KEY (actor_employee_id)
        REFERENCES employees(employee_id)
) ENGINE=InnoDB;

INSERT INTO permissions (permission_key, description) VALUES
    ('backup.manage', 'Create, verify and view ITOMS backup history'),
    ('backup.restore', 'Perform isolated ITOMS backup restore tests')
ON DUPLICATE KEY UPDATE description=VALUES(description);

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM application_roles r
JOIN permissions p ON p.permission_key IN ('backup.manage','backup.restore')
WHERE r.role_name='Initial System Administrator' AND r.is_system_role=TRUE
ON DUPLICATE KEY UPDATE permission_id=VALUES(permission_id);
