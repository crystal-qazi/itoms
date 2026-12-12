-- First-class employee-facing Helpdesk complaint cases and links to existing work.
INSERT INTO system_modules (module_key,module_name,description,is_enabled,is_core,sort_order)
VALUES ('complaints','Helpdesk Complaints','Employee complaint intake and tracking',TRUE,FALSE,15)
ON DUPLICATE KEY UPDATE module_name=VALUES(module_name),description=VALUES(description),is_core=FALSE,sort_order=VALUES(sort_order);
INSERT INTO permissions (permission_key,description) VALUES
('complaint.create','Submit Helpdesk complaints'),('complaint.read','Read complaints within granted scope'),
('complaint.update','Update complaint lifecycle'),('complaint.comment','Add public complaint replies'),
('complaint.comment.internal','Read and add internal complaint notes'),('complaint.link','Link existing Incidents and Service Requests'),('complaint.assign','Assign complaints to authorized teams and team members')
ON DUPLICATE KEY UPDATE description=VALUES(description);
CREATE TABLE IF NOT EXISTS complaint_cases (
 complaint_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, complaint_number VARCHAR(40) NOT NULL UNIQUE,
 title VARCHAR(240) NOT NULL, description MEDIUMTEXT NOT NULL, category_id BIGINT UNSIGNED NULL,
 requester_employee_id BIGINT UNSIGNED NOT NULL, assigned_team_id BIGINT UNSIGNED NULL, assigned_employee_id BIGINT UNSIGNED NULL,
 priority ENUM('LOW','MEDIUM','HIGH','CRITICAL') NOT NULL DEFAULT 'MEDIUM',
 severity ENUM('LOW','MEDIUM','HIGH','CRITICAL') NOT NULL DEFAULT 'MEDIUM',
 affected_users INT UNSIGNED NOT NULL DEFAULT 1,
 status ENUM('SUBMITTED','TRIAGED','IN_PROGRESS','WAITING_FOR_REQUESTER','RESOLVED','CLOSED','CANCELLED') NOT NULL DEFAULT 'SUBMITTED',
 resolution_summary MEDIUMTEXT NULL, first_response_due_at DATETIME NULL, resolution_due_at DATETIME NULL,
 first_responded_at DATETIME NULL, resolved_at DATETIME NULL, closed_at DATETIME NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 INDEX idx_complaint_requester (requester_employee_id,status,created_at),
 INDEX idx_complaint_team (assigned_team_id,status,created_at),
 CONSTRAINT fk_complaint_category FOREIGN KEY (category_id) REFERENCES system_categories(category_id),
 CONSTRAINT fk_complaint_requester FOREIGN KEY (requester_employee_id) REFERENCES employees(employee_id),
 CONSTRAINT fk_complaint_team FOREIGN KEY (assigned_team_id) REFERENCES teams(team_id),
 CONSTRAINT fk_complaint_assignee FOREIGN KEY (assigned_employee_id) REFERENCES employees(employee_id)
);
CREATE TABLE IF NOT EXISTS complaint_comments (
 comment_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, complaint_id BIGINT UNSIGNED NOT NULL,
 author_employee_id BIGINT UNSIGNED NOT NULL, body MEDIUMTEXT NOT NULL,
 is_internal BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_complaint_comments (complaint_id,created_at,comment_id),
 CONSTRAINT fk_complaint_comment_case FOREIGN KEY (complaint_id) REFERENCES complaint_cases(complaint_id),
 CONSTRAINT fk_complaint_comment_author FOREIGN KEY (author_employee_id) REFERENCES employees(employee_id)
);
CREATE TABLE IF NOT EXISTS complaint_activity (
 activity_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, complaint_id BIGINT UNSIGNED NOT NULL,
 actor_employee_id BIGINT UNSIGNED NULL, activity_key VARCHAR(120) NOT NULL,
 old_value VARCHAR(1000) NULL, new_value VARCHAR(1000) NULL,
 is_requester_visible BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_complaint_activity (complaint_id,created_at,activity_id),
 CONSTRAINT fk_complaint_activity_case FOREIGN KEY (complaint_id) REFERENCES complaint_cases(complaint_id),
 CONSTRAINT fk_complaint_activity_actor FOREIGN KEY (actor_employee_id) REFERENCES employees(employee_id)
);
CREATE TABLE IF NOT EXISTS complaint_incident_links (
 link_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, complaint_id BIGINT UNSIGNED NOT NULL,
 ticket_id BIGINT UNSIGNED NOT NULL, linked_by BIGINT UNSIGNED NOT NULL,
 linked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_complaint_incident (complaint_id,ticket_id),
 CONSTRAINT fk_complaint_incident_case FOREIGN KEY (complaint_id) REFERENCES complaint_cases(complaint_id),
 CONSTRAINT fk_complaint_incident_ticket FOREIGN KEY (ticket_id) REFERENCES incident_tickets(ticket_id),
 CONSTRAINT fk_complaint_incident_actor FOREIGN KEY (linked_by) REFERENCES employees(employee_id)
);
CREATE TABLE IF NOT EXISTS complaint_service_request_links (
 link_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, complaint_id BIGINT UNSIGNED NOT NULL,
 request_id BIGINT UNSIGNED NOT NULL, linked_by BIGINT UNSIGNED NOT NULL,
 linked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_complaint_service_request (complaint_id,request_id),
 CONSTRAINT fk_complaint_sr_case FOREIGN KEY (complaint_id) REFERENCES complaint_cases(complaint_id),
 CONSTRAINT fk_complaint_sr_request FOREIGN KEY (request_id) REFERENCES service_requests(request_id),
 CONSTRAINT fk_complaint_sr_actor FOREIGN KEY (linked_by) REFERENCES employees(employee_id)
);
INSERT INTO role_permissions (role_id,permission_id)
SELECT r.role_id,p.permission_id FROM application_roles r JOIN permissions p
 ON p.permission_key IN ('complaint.create','complaint.read','complaint.update','complaint.comment','complaint.comment.internal','complaint.link','complaint.assign')
WHERE r.role_name='Initial System Administrator' AND r.is_system_role=TRUE
ON DUPLICATE KEY UPDATE permission_id=VALUES(permission_id);
