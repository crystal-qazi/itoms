-- Grant the audit viewer to the initial system administrator role.
-- The viewer itself applies a department boundary to every query.
INSERT INTO permissions (permission_key,description) VALUES
('audit.read','Read department-scoped security and administrative audit events')
ON DUPLICATE KEY UPDATE description=VALUES(description);

INSERT INTO role_permissions (role_id,permission_id)
SELECT r.role_id,p.permission_id
FROM application_roles r
JOIN permissions p ON p.permission_key='audit.read'
WHERE r.role_name='Initial System Administrator' AND r.is_system_role=TRUE
ON DUPLICATE KEY UPDATE permission_id=VALUES(permission_id);
