-- Nested employee-owned document folders with inherited, revocable ACLs.
CREATE TABLE IF NOT EXISTS document_folders (
    folder_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    parent_folder_id BIGINT UNSIGNED NULL,
    folder_name VARCHAR(120) NOT NULL,
    owner_employee_id BIGINT UNSIGNED NOT NULL,
    created_by BIGINT UNSIGNED NOT NULL,
    parent_scope_key BIGINT UNSIGNED
        GENERATED ALWAYS AS (IFNULL(parent_folder_id, 0)) STORED,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_document_folder_owner_parent_name
        (owner_employee_id, parent_scope_key, folder_name),
    INDEX idx_document_folder_parent (parent_folder_id, folder_id),
    INDEX idx_document_folder_owner (owner_employee_id, folder_id),
    CONSTRAINT fk_document_folder_parent
        FOREIGN KEY (parent_folder_id) REFERENCES document_folders(folder_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_document_folder_owner
        FOREIGN KEY (owner_employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_document_folder_creator
        FOREIGN KEY (created_by) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS document_folder_access (
    folder_id BIGINT UNSIGNED NOT NULL,
    employee_id BIGINT UNSIGNED NOT NULL,
    access_level ENUM('READ','UPLOAD','MANAGE') NOT NULL,
    granted_by BIGINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (folder_id, employee_id),
    INDEX idx_document_folder_access_employee (employee_id, folder_id),
    CONSTRAINT fk_document_folder_access_folder
        FOREIGN KEY (folder_id) REFERENCES document_folders(folder_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_document_folder_access_employee
        FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
    CONSTRAINT fk_document_folder_access_grantor
        FOREIGN KEY (granted_by) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

ALTER TABLE managed_files
    ADD COLUMN folder_id BIGINT UNSIGNED NULL AFTER uploaded_by,
    ADD INDEX idx_managed_files_folder (folder_id, created_at),
    ADD CONSTRAINT fk_managed_files_folder
        FOREIGN KEY (folder_id) REFERENCES document_folders(folder_id)
        ON DELETE SET NULL;

INSERT INTO permissions (permission_key, description) VALUES
    ('document.folder.create', 'Create root folders in Document Management')
ON DUPLICATE KEY UPDATE description=VALUES(description);
