"""Loopback-only development identity resolution for temporary auth bypass."""
from __future__ import annotations

from dataclasses import dataclass

from itoms.db.connection import get_connection


class DevelopmentIdentityError(RuntimeError):
    """Configured development employee/account is missing or inactive."""


@dataclass(frozen=True)
class DevelopmentIdentity:
    employee_id: int
    account_id: int


def load_development_identity(employee_id: int) -> DevelopmentIdentity:
    """Resolve a real active employee and its real active account; never synthesize IDs."""
    if not isinstance(employee_id, int) or isinstance(employee_id, bool) or employee_id <= 0:
        raise DevelopmentIdentityError(
            "Set ITOMS_AUTH_BYPASS_EMPLOYEE_ID to an existing active employee ID."
        )
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT e.employee_id, a.account_id
               FROM employees e
               JOIN user_accounts a ON a.employee_id=e.employee_id
               WHERE e.employee_id=%s AND e.is_active=TRUE
                 AND a.account_status='ACTIVE'
               LIMIT 1""",
            (employee_id,),
        )
        row = cur.fetchone()
        if not row:
            raise DevelopmentIdentityError(
                "The configured development identity is unavailable. Verify that an "
                "active employee and a linked ACTIVE user account both exist."
            )
        return DevelopmentIdentity(employee_id=int(row[0]), account_id=int(row[1]))
    finally:
        cur.close()
        conn.close()
