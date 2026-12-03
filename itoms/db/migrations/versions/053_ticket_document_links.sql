-- Explicit link table for attaching managed documents to operational tickets.
-- Reuses the managed-documents pipeline; no parallel upload path.
CREATE TABLE IF NOT EXISTS ticket_document_links (
  link_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  ticket_type ENUM('incident','service_request','change') NOT NULL,
  ticket_id BIGINT UNSIGNED NOT NULL,
  file_id BIGINT UNSIGNED NOT NULL,
  attached_by BIGINT UNSIGNED NOT NULL,
  attached_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_ticket_document_link (ticket_type, ticket_id, file_id),
  KEY idx_ticket_document_link_ticket (ticket_type, ticket_id),
  KEY idx_ticket_document_link_file (file_id),
  CONSTRAINT fk_ticket_document_link_file FOREIGN KEY (file_id) REFERENCES managed_files(file_id),
  CONSTRAINT fk_ticket_document_link_actor FOREIGN KEY (attached_by) REFERENCES employees(employee_id)
);
