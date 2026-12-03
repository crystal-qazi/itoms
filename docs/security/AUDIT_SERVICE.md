# Audit Service

The audit service writes structured events to the audit-event table with parameterized SQL. Audit writes fail loudly rather than being silently dropped.

**Do not include** passwords, MFA secrets, recovery codes, session tokens, API keys, raw request bodies, or sensitive personal data in the details payload. Use stable event keys and sanitized identifiers. Service integrations must decide how to handle audit write failure before allowing sensitive state changes.

## Audit reader

The administration viewer is exposed at `/admin/audit/` and requires the `audit.read` permission. The reader enforces the employee's DEPARTMENT scope against the employee's active department and returns only events attributed to employees in that same department. Events with a null/system actor are excluded from this department view. Do not replace this filter with an unrestricted query or rely on hiding the navigation link as authorization.

The viewer supports event, actor, target type/ID, outcome and date-range filters. CSV export uses the same permission and department-filtered query. Structured details are recursively redacted for recognized password, token, secret, key and credential fields before rendering or export. CSV values beginning with spreadsheet formula characters are neutralized.
