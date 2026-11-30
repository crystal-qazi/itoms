"""Guarded synthetic starter-data seeder for local ITOMS development."""
from flask import current_app
from itoms.db.connection import get_connection


def seed_demo_data():
    cfg = current_app.config
    if str(cfg.get("ENVIRONMENT", "")).lower() != "development":
        raise ValueError("Set ITOMS_ENVIRONMENT=development before seeding.")
    if cfg.get("DB_NAME") != "itoms_dev":
        raise ValueError("Demo seeding is restricted to itoms_dev.")
    if str(cfg.get("DB_HOST", "")).strip().lower() not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Demo seeding is restricted to a loopback MySQL host.")
    conn = get_connection()
    cur = conn.cursor()
    counts = {"departments": 0, "teams": 0, "employees": 0,
              "disabled_accounts": 0, "roles": 0, "categories": 0,
              "service_requests": 0, "comments": 0}
    try:
        cur.execute("SELECT DATABASE()")
        if cur.fetchone()[0] != "itoms_dev":
            raise ValueError("Connected schema is not itoms_dev.")
        cur.execute("SELECT COUNT(*) FROM schema_migrations")
        if int(cur.fetchone()[0]) < 44:
            raise ValueError("Apply all migrations before demo seeding.")

        departments = ("DEMO - IT Operations", "DEMO - Human Resources",
                       "DEMO - Finance", "DEMO - Facilities")
        department_ids = []
        for name in departments:
            cur.execute("SELECT department_id FROM departments WHERE department_name=%s", (name,))
            row = cur.fetchone()
            if row:
                ident = int(row[0])
            else:
                cur.execute("INSERT INTO departments (department_name,is_active) VALUES (%s,TRUE)", (name,))
                ident = int(cur.lastrowid)
            department_ids.append(ident)
            counts["departments"] += 1

        team_specs = (
            ("DEMO - Service Desk", 0), ("DEMO - Infrastructure", 0),
            ("DEMO - HR Operations", 1), ("DEMO - Recruitment", 1),
            ("DEMO - Accounts Payable", 2), ("DEMO - Payroll", 2),
            ("DEMO - Maintenance", 3), ("DEMO - Workplace", 3))
        team_ids = []
        for name, dept_index in team_specs:
            cur.execute("SELECT team_id FROM teams WHERE department_id=%s AND team_name=%s",
                        (department_ids[dept_index], name))
            row = cur.fetchone()
            if row:
                ident = int(row[0])
            else:
                cur.execute("INSERT INTO teams (department_id,team_name,is_active) VALUES (%s,%s,TRUE)",
                            (department_ids[dept_index], name))
                ident = int(cur.lastrowid)
            team_ids.append(ident)
            counts["teams"] += 1

        people = (
            ("Requester One",0,0,"Requester"),("Requester Two",0,0,"Requester"),
            ("Service Agent One",0,0,"Agent"),("Service Agent Two",0,1,"Agent"),
            ("IT Team Lead",0,0,"Lead"),("HR Requester One",1,2,"Requester"),
            ("HR Requester Two",1,3,"Requester"),("HR Agent One",1,2,"Agent"),
            ("HR Agent Two",1,3,"Agent"),("HR Team Lead",1,2,"Lead"),
            ("Finance Requester One",2,4,"Requester"),("Finance Requester Two",2,5,"Requester"),
            ("Finance Agent",2,4,"Agent"),("Finance Team Lead",2,4,"Lead"),
            ("Facilities Requester",3,6,"Requester"),("Facilities Agent",3,6,"Agent"))
        employee_ids, roles_by_person = [], []
        for n, (label, dept_index, team_index, role) in enumerate(people, 1):
            code = "DEMO-EMP-%03d" % n
            cur.execute("SELECT employee_id FROM employees WHERE employee_code=%s", (code,))
            row = cur.fetchone()
            if row:
                employee_id = int(row[0])
            else:
                cur.execute("""INSERT INTO employees
                    (employee_code,full_name,email,job_title,department_id,is_active)
                    VALUES (%s,%s,%s,%s,%s,TRUE)""",
                    (code, "Demo " + label, "demo%02d@example.invalid" % n,
                     "Demo " + role, department_ids[dept_index]))
                employee_id = int(cur.lastrowid)
            employee_ids.append(employee_id)
            roles_by_person.append((role, team_index))
            counts["employees"] += 1
            cur.execute("INSERT IGNORE INTO employee_team_memberships (employee_id,team_id,is_primary) VALUES (%s,%s,TRUE)",
                        (employee_id, team_ids[team_index]))
            cur.execute("SELECT account_status FROM user_accounts WHERE employee_id=%s", (employee_id,))
            account = cur.fetchone()
            if account and account[0] != "DISABLED":
                raise ValueError("%s has a non-disabled account; refusing to change it." % code)
            if not account:
                cur.execute("""INSERT INTO user_accounts
                    (employee_id,username,password_hash,account_status,must_change_password,mfa_enabled)
                    VALUES (%s,%s,%s,'DISABLED',TRUE,FALSE)""",
                    (employee_id, code.lower().replace("-", "_"), "DISABLED-DEMO-NO-LOGIN-" + str(n)))
                counts["disabled_accounts"] += 1

        role_defs = {
            "DEMO - Requester": ("Own-scope demo service requests.", ("service_request.create","service_request.read")),
            "DEMO - Service Agent": ("Team-scoped demo handling.", ("service_request.read","service_request.update","service_request.assign")),
            "DEMO - Team Lead": ("Team-scoped demo oversight.", ("service_request.read","service_request.update","service_request.assign"))}
        role_ids = {}
        for role_name, (description, permission_keys) in role_defs.items():
            cur.execute("SELECT role_id FROM application_roles WHERE role_name=%s", (role_name,))
            row = cur.fetchone()
            if row:
                role_id = int(row[0])
            else:
                cur.execute("INSERT INTO application_roles (role_name,description,is_system_role,is_active) VALUES (%s,%s,FALSE,TRUE)",
                            (role_name, description))
                role_id = int(cur.lastrowid)
            role_ids[role_name] = role_id
            counts["roles"] += 1
            for key in permission_keys:
                cur.execute("SELECT permission_id FROM permissions WHERE permission_key=%s", (key,))
                permission = cur.fetchone()
                if not permission:
                    raise ValueError("Required permission missing: " + key)
                cur.execute("INSERT IGNORE INTO role_permissions (role_id,permission_id) VALUES (%s,%s)",
                            (role_id, permission[0]))

        for employee_id, (role, team_index) in zip(employee_ids, roles_by_person):
            role_name = {"Requester":"DEMO - Requester","Agent":"DEMO - Service Agent","Lead":"DEMO - Team Lead"}[role]
            scope = "OWN" if role == "Requester" else "TEAM"
            reference = str(employee_id) if role == "Requester" else str(team_ids[team_index])
            cur.execute("""SELECT assignment_id FROM employee_role_assignments
                WHERE employee_id=%s AND role_id=%s AND scope_type=%s AND scope_reference=%s AND is_active=TRUE""",
                (employee_id, role_ids[role_name], scope, reference))
            if not cur.fetchone():
                cur.execute("""INSERT INTO employee_role_assignments
                    (employee_id,role_id,scope_type,scope_reference,is_active) VALUES (%s,%s,%s,%s,TRUE)""",
                    (employee_id, role_ids[role_name], scope, reference))
            if role == "Lead":
                cur.execute("INSERT IGNORE INTO team_management_assignments (manager_employee_id,team_id) VALUES (%s,%s)",
                            (employee_id, team_ids[team_index]))

        category_specs = (
            ("DEMO - Account Access","Synthetic account and access requests."),
            ("DEMO - Hardware","Synthetic device and peripheral requests."),
            ("DEMO - Software","Synthetic software installation requests."),
            ("DEMO - HR Support","Synthetic employee and HR requests."),
            ("DEMO - Finance Support","Synthetic finance and payroll requests."),
            ("DEMO - Facilities","Synthetic workplace and maintenance requests."))
        category_ids = []
        for name, description in category_specs:
            cur.execute("SELECT category_id FROM service_request_categories WHERE category_name=%s", (name,))
            row = cur.fetchone()
            if row:
                category_id = int(row[0])
            else:
                cur.execute("""INSERT INTO service_request_categories
                    (category_name,description,is_active,created_by) VALUES (%s,%s,TRUE,%s)""",
                    (name, description, employee_ids[4]))
                category_id = int(cur.lastrowid)
            category_ids.append(category_id)
            counts["categories"] += 1

        samples = (
            ("Request access to shared folder",0,"HIGH","OPEN"),
            ("Laptop keyboard replacement",1,"MEDIUM","IN_PROGRESS"),
            ("Install approved PDF reader",2,"LOW","COMPLETED"),
            ("Reset test application access",0,"HIGH","ON_HOLD"),
            ("New starter workstation setup",1,"MEDIUM","OPEN"),
            ("Update employee contact details",3,"LOW","OPEN"),
            ("HR policy document request",3,"MEDIUM","IN_PROGRESS"),
            ("Recruitment mailbox access",0,"HIGH","OPEN"),
            ("Employee onboarding checklist",3,"MEDIUM","COMPLETED"),
            ("Leave balance clarification",3,"LOW","OPEN"),
            ("Supplier invoice status",4,"MEDIUM","OPEN"),
            ("Payroll statement copy",4,"LOW","IN_PROGRESS"),
            ("Finance shared drive access",0,"HIGH","OPEN"),
            ("Month-end report assistance",4,"CRITICAL","ON_HOLD"),
            ("Office light repair",5,"MEDIUM","OPEN"),
            ("Meeting room projector check",5,"LOW","COMPLETED"),
            ("Replace damaged mouse",1,"LOW","OPEN"),
            ("Shared mailbox permission",0,"HIGH","IN_PROGRESS"),
            ("Payroll form assistance",4,"HIGH","OPEN"),
            ("Air conditioning inspection",5,"MEDIUM","OPEN"))
        for n, (title, cat_index, priority, status) in enumerate(samples, 1):
            number = "DEMO-SR-%04d" % n
            cur.execute("SELECT request_id FROM service_requests WHERE request_number=%s", (number,))
            if not cur.fetchone():
                requester_index = (n - 1) % len(employee_ids)
                assignee_index = (requester_index + 2) % len(employee_ids)
                cur.execute("""INSERT INTO service_requests
                    (request_number,title,description,category_id,requester_employee_id,
                     assigned_employee_id,assigned_team_id,priority,status,created_by,
                     resolution_notes,pending_reason,completed_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                            IF(%s='COMPLETED',CURRENT_TIMESTAMP,NULL))""",
                    (number,title,"Synthetic demo scenario: " + title + ".",
                     category_ids[cat_index],employee_ids[requester_index],employee_ids[assignee_index],
                     team_ids[roles_by_person[assignee_index][1]],priority,status,
                     employee_ids[requester_index],
                     "Demo resolution recorded." if status == "COMPLETED" else None,
                     "Waiting for demo requester information." if status == "ON_HOLD" else None,status))
                request_id = int(cur.lastrowid)
                cur.execute("""INSERT INTO service_request_activity
                    (request_id,actor_employee_id,activity_key,new_value,reason)
                    VALUES (%s,%s,'DEMO_REQUEST_CREATED',%s,'Synthetic starter data')""",
                    (request_id,employee_ids[requester_index],status))
                cur.execute("""INSERT INTO service_request_comments
                    (request_id,author_employee_id,body) VALUES (%s,%s,%s)""",
                    (request_id,employee_ids[requester_index],"Demo comment for UI testing."))
                counts["comments"] += 1
            counts["service_requests"] += 1
        conn.commit()
        return counts
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
