-- System Settings: auditable configuration catalogue for ITOMS modules.
INSERT INTO permissions (permission_key,description) VALUES
('system.settings.manage','Manage ITOMS system modules, taxonomy, workflows, notification rules and approval policies')
ON DUPLICATE KEY UPDATE description=VALUES(description);

CREATE TABLE IF NOT EXISTS system_modules (
    module_key VARCHAR(80) PRIMARY KEY,
    module_name VARCHAR(150) NOT NULL,
    description VARCHAR(500) NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    is_core BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order SMALLINT UNSIGNED NOT NULL DEFAULT 100,
    updated_by BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_system_module_updater FOREIGN KEY (updated_by) REFERENCES employees(employee_id)
);

INSERT INTO system_modules (module_key,module_name,description,is_enabled,is_core,sort_order) VALUES
('incidents','Helpdesk & Incidents','Incident and helpdesk operations',TRUE,FALSE,10),
('service_requests','Service Requests','IT service request lifecycle',TRUE,FALSE,20),
('problems','Problem Management','Problem and known-error management',TRUE,FALSE,30),
('engineering_tasks','Engineering Tasks','Central engineering task management',TRUE,FALSE,40),
('service_inventory','Service Inventory','IT service and software inventory',TRUE,FALSE,50),
('projects','Project Management','Projects, tasks and milestones',TRUE,FALSE,60),
('assets','Assets & Maintenance','Hardware asset inventory and maintenance',TRUE,FALSE,70),
('operations','Technical Operations','Network, infrastructure and Oracle operations',TRUE,FALSE,80),
('training','IT Training','Training sessions and attendance',TRUE,FALSE,90),
('vendors','Vendor Directory','Vendor contact directory',TRUE,FALSE,100),
('reports','Reporting','Operational reports and dashboards',TRUE,FALSE,110),
('documents','Document Management','Controlled documents and files',TRUE,FALSE,120),
('changes','Change Management','IT change lifecycle',TRUE,FALSE,130),
('releases','Software Releases','Software release management',TRUE,FALSE,140),
('sqa','SQA Management','Software quality assurance',TRUE,FALSE,150),
('notifications','Notifications','Shared notification infrastructure',TRUE,TRUE,900),
('approvals','Approvals','Shared sequential approval infrastructure',TRUE,TRUE,910)
ON DUPLICATE KEY UPDATE module_name=VALUES(module_name),description=VALUES(description),is_core=VALUES(is_core),sort_order=VALUES(sort_order);

CREATE TABLE IF NOT EXISTS system_categories (
    category_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    module_key VARCHAR(80) NOT NULL,
    parent_category_id BIGINT UNSIGNED NULL,
    category_name VARCHAR(120) NOT NULL,
    description VARCHAR(500) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by BIGINT UNSIGNED NOT NULL,
    updated_by BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    parent_scope_id BIGINT UNSIGNED GENERATED ALWAYS AS (IFNULL(parent_category_id,0)) STORED,
    UNIQUE KEY uq_system_category_module_parent_name (module_key,parent_scope_id,category_name),
    INDEX idx_system_category_module_active (module_key,is_active,category_name),
    CONSTRAINT fk_system_category_module FOREIGN KEY (module_key) REFERENCES system_modules(module_key),
    CONSTRAINT fk_system_category_parent FOREIGN KEY (parent_category_id) REFERENCES system_categories(category_id),
    CONSTRAINT fk_system_category_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id),
    CONSTRAINT fk_system_category_updater FOREIGN KEY (updated_by) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS system_workflows (
    workflow_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    module_key VARCHAR(80) NOT NULL,
    workflow_key VARCHAR(100) NOT NULL,
    workflow_name VARCHAR(150) NOT NULL,
    description VARCHAR(500) NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_by BIGINT UNSIGNED NOT NULL,
    updated_by BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_system_workflow_module_key (module_key,workflow_key),
    CONSTRAINT fk_system_workflow_module FOREIGN KEY (module_key) REFERENCES system_modules(module_key),
    CONSTRAINT fk_system_workflow_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id),
    CONSTRAINT fk_system_workflow_updater FOREIGN KEY (updated_by) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS system_workflow_statuses (
    status_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    workflow_id BIGINT UNSIGNED NOT NULL,
    status_key VARCHAR(80) NOT NULL,
    status_label VARCHAR(120) NOT NULL,
    is_initial BOOLEAN NOT NULL DEFAULT FALSE,
    is_final BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order SMALLINT UNSIGNED NOT NULL DEFAULT 100,
    created_by BIGINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_system_workflow_status_key (workflow_id,status_key),
    INDEX idx_system_workflow_status_order (workflow_id,is_active,sort_order),
    CONSTRAINT fk_system_workflow_status_workflow FOREIGN KEY (workflow_id) REFERENCES system_workflows(workflow_id),
    CONSTRAINT fk_system_workflow_status_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS system_workflow_transitions (
    transition_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    workflow_id BIGINT UNSIGNED NOT NULL,
    from_status_id BIGINT UNSIGNED NOT NULL,
    to_status_id BIGINT UNSIGNED NOT NULL,
    action_key VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by BIGINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_system_workflow_transition (workflow_id,from_status_id,to_status_id,action_key),
    INDEX idx_system_workflow_transition_from (workflow_id,from_status_id,is_active),
    CONSTRAINT fk_system_transition_workflow FOREIGN KEY (workflow_id) REFERENCES system_workflows(workflow_id),
    CONSTRAINT fk_system_transition_from FOREIGN KEY (from_status_id) REFERENCES system_workflow_statuses(status_id),
    CONSTRAINT fk_system_transition_to FOREIGN KEY (to_status_id) REFERENCES system_workflow_statuses(status_id),
    CONSTRAINT fk_system_transition_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS system_notification_rules (
    rule_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    rule_key VARCHAR(100) NOT NULL UNIQUE,
    module_key VARCHAR(80) NOT NULL,
    event_key VARCHAR(120) NOT NULL,
    recipient_type ENUM('REQUESTER','ASSIGNEE','TEAM','ROLE','EMPLOYEE') NOT NULL,
    recipient_reference VARCHAR(255) NULL,
    channel ENUM('IN_APP','EMAIL') NOT NULL DEFAULT 'IN_APP',
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_by BIGINT UNSIGNED NOT NULL,
    updated_by BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_system_notification_event (module_key,event_key,is_enabled),
    CONSTRAINT fk_system_notification_module FOREIGN KEY (module_key) REFERENCES system_modules(module_key),
    CONSTRAINT fk_system_notification_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id),
    CONSTRAINT fk_system_notification_updater FOREIGN KEY (updated_by) REFERENCES employees(employee_id)
);

CREATE TABLE IF NOT EXISTS system_approval_policies (
    policy_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    module_key VARCHAR(80) NOT NULL,
    request_type VARCHAR(80) NOT NULL,
    policy_name VARCHAR(150) NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    min_approvers TINYINT UNSIGNED NOT NULL DEFAULT 1,
    max_approvers TINYINT UNSIGNED NOT NULL DEFAULT 1,
    sequential BOOLEAN NOT NULL DEFAULT TRUE,
    allow_self_approval BOOLEAN NOT NULL DEFAULT FALSE,
    approver_role_id BIGINT UNSIGNED NULL,
    created_by BIGINT UNSIGNED NOT NULL,
    updated_by BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_system_approval_policy (module_key,request_type),
    CONSTRAINT fk_system_approval_module FOREIGN KEY (module_key) REFERENCES system_modules(module_key),
    CONSTRAINT fk_system_approval_role FOREIGN KEY (approver_role_id) REFERENCES application_roles(role_id),
    CONSTRAINT fk_system_approval_creator FOREIGN KEY (created_by) REFERENCES employees(employee_id),
    CONSTRAINT fk_system_approval_updater FOREIGN KEY (updated_by) REFERENCES employees(employee_id)
);

INSERT INTO role_permissions (role_id,permission_id)
SELECT r.role_id,p.permission_id FROM application_roles r
JOIN permissions p ON p.permission_key='system.settings.manage'
WHERE r.role_name='Initial System Administrator' AND r.is_system_role=TRUE
ON DUPLICATE KEY UPDATE permission_id=VALUES(permission_id);
