"""MySQL integration tests for notification outbox recovery and replay."""
from __future__ import annotations

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ITOMS_RUN_MYSQL_INTEGRATION") != "1",
    reason="requires the dedicated MySQL integration database",
)


@pytest.fixture()
def notification_fixture():
    from itoms import create_app
    from itoms.config import Config
    from itoms.db.connection import get_connection

    class MySQLTestConfig(Config):
        TESTING = True
        SECRET_KEY = "mysql-integration-only"
        DB_HOST = os.environ["ITOMS_DB_HOST"]
        DB_PORT = int(os.environ.get("ITOMS_DB_PORT", "3306"))
        DB_NAME = os.environ["ITOMS_DB_NAME"]
        DB_USER = os.environ["ITOMS_DB_USER"]
        DB_PASSWORD = os.environ["ITOMS_DB_PASSWORD"]

    app = create_app(MySQLTestConfig)
    context = app.app_context()
    context.push()
    suffix = uuid.uuid4().hex[:12]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO departments (department_name) VALUES (%s)", (f"Notify Test {suffix}",))
        department_id = int(cursor.lastrowid)
        cursor.execute(
            """INSERT INTO employees (employee_code,full_name,email,department_id,is_active)
               VALUES (%s,%s,%s,%s,TRUE)""",
            (f"NTF-{suffix}", f"Notify Test Employee {suffix}", f"notify-{suffix}@example.invalid", department_id),
        )
        employee_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO application_roles (role_name,description) VALUES (%s,%s)",
            (f"Notify Test Role {suffix}", "Temporary integration role"),
        )
        role_id = int(cursor.lastrowid)
        for key in ("notifications.send", "notifications.outbox.replay"):
            cursor.execute("SELECT permission_id FROM permissions WHERE permission_key=%s", (key,))
            permission = cursor.fetchone()
            assert permission, f"{key} must be seeded by migrations"
            cursor.execute("INSERT INTO role_permissions (role_id,permission_id) VALUES (%s,%s)", (role_id, permission[0]))
        cursor.execute(
            """INSERT INTO employee_role_assignments
               (employee_id,role_id,scope_type,is_active) VALUES (%s,%s,'OWN',TRUE)""",
            (employee_id, role_id),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    data = {"employee_id": employee_id, "department_id": department_id, "role_id": role_id}
    yield data

    cleanup = get_connection()
    cursor = cleanup.cursor()
    try:
        cursor.execute(
            """DELETE o FROM notification_outbox o JOIN notifications n
               ON n.notification_id=o.notification_id WHERE n.recipient_employee_id=%s""",
            (employee_id,),
        )
        cursor.execute("DELETE FROM notifications WHERE recipient_employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM audit_events WHERE actor_employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM employee_role_assignments WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM role_permissions WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM application_roles WHERE role_id=%s", (role_id,))
        cursor.execute("DELETE FROM employees WHERE employee_id=%s", (employee_id,))
        cursor.execute("DELETE FROM departments WHERE department_id=%s", (department_id,))
        cleanup.commit()
    except Exception:
        cleanup.rollback()
        raise
    finally:
        cursor.close()
        cleanup.close()
        context.pop()


def test_outbox_process_recover_and_audited_replay(notification_fixture, monkeypatch):
    from itoms.services.notifications import (
        create_notification, process_in_app_outbox_batch, recover_stale_outbox,
        replay_dead_letter,
    )
    from itoms.db.connection import get_connection

    employee_id = notification_fixture["employee_id"]
    notification_id = create_notification(
        actor_employee_id=employee_id, recipient_employee_id=employee_id,
        notification_type="TEST", title="Outbox test", body="Notification body",
        channels=("IN_APP", "EMAIL"),
    )
    assert process_in_app_outbox_batch(batch_size=10) == 1

    from flask import current_app
    current_app.config.update(
        SMTP_HOST="smtp.example.invalid", SMTP_FROM="itoms@example.invalid",
        SMTP_USE_STARTTLS=True, SMTP_USE_SSL=False,
    )
    delivered = []
    from itoms.services import notifications
    monkeypatch.setattr(
        notifications, "_send_notification_email",
        lambda item_id: delivered.append(item_id),
    )
    assert notifications.process_email_outbox_batch(batch_size=10) == 1
    assert delivered == [notification_id]

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """SELECT outbox_id,delivery_status FROM notification_outbox
               WHERE notification_id=%s AND channel='IN_APP'""",
            (notification_id,),
        )
        outbox_id, status = cursor.fetchone()
        assert status == "SENT"
        cursor.execute(
            """SELECT delivery_status FROM notification_outbox
               WHERE notification_id=%s AND channel='EMAIL'""",
            (notification_id,),
        )
        assert cursor.fetchone()[0] == "SENT"
        cursor.execute(
            """UPDATE notification_outbox SET delivery_status='PROCESSING',
               locked_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 600 SECOND)
               WHERE outbox_id=%s""",
            (outbox_id,),
        )
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    recovered = recover_stale_outbox(stale_after_seconds=300)
    assert recovered == {"recovered": 1, "dead_lettered": 0}

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("UPDATE notification_outbox SET delivery_status='DEAD' WHERE outbox_id=%s", (outbox_id,))
        connection.commit()
    finally:
        cursor.close()
        connection.close()
    replay_dead_letter(actor_employee_id=employee_id, outbox_id=outbox_id)

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT delivery_status,attempt_count FROM notification_outbox WHERE outbox_id=%s", (outbox_id,))
        assert cursor.fetchone() == ("PENDING", 0)
        cursor.execute(
            """SELECT COUNT(*) FROM audit_events
               WHERE actor_employee_id=%s AND event_key='NOTIFICATION_OUTBOX_REPLAYED'""",
            (employee_id,),
        )
        assert cursor.fetchone()[0] == 1
    finally:
        cursor.close()
        connection.close()




def test_eight_concurrent_outbox_claimers_receive_disjoint_batches(
    notification_fixture, monkeypatch,
):
    """Eight simultaneous workers must partition 80 due outbox rows exactly once.

    The safety contract is exactly-once delivery: no row claimed twice across
    all workers/rounds, and every row of this test claimed eventually. A
    single round may legitimately return short or empty batches: other test
    files run before this one in the same CI process and leave due PENDING
    rows in the global outbox, and FOR UPDATE SKIP LOCKED is allowed to skip
    rows locked by concurrent claimers (MySQL can stop a round early once it
    has scanned locked duplicates of the same value). Therefore the barrier-
    synchronized first round is followed by bounded additional rounds until
    this test's own rows are fully partitioned.
    """
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from flask import current_app
    from itoms.services import notifications
    from itoms.services.notifications import claim_outbox_batch, create_notification

    employee_id = notification_fixture["employee_id"]
    app = current_app._get_current_object()
    for index in range(80):
        create_notification(
            actor_employee_id=employee_id,
            recipient_employee_id=employee_id,
            notification_type="OUTBOX_EIGHT_WORKER_CONCURRENCY",
            title=f"Eight-worker claim {index}",
            body="Each queued item must be claimed by exactly one worker.",
            channels=("IN_APP",),
        )

    own_connection = notifications.get_connection()
    own_cursor = own_connection.cursor()
    try:
        own_cursor.execute(
            """SELECT o.outbox_id FROM notification_outbox o
               JOIN notifications n ON n.notification_id=o.notification_id
               WHERE n.notification_type='OUTBOX_EIGHT_WORKER_CONCURRENCY'"""
        )
        own_ids = {int(row[0]) for row in own_cursor.fetchall()}
    finally:
        own_cursor.close()
        own_connection.close()
    assert len(own_ids) == 80

    connection_barrier = Barrier(8)
    barrier_gate = threading.Lock()
    connection_calls = {"count": 0}
    original_get_connection = notifications.get_connection

    def synchronized_connection():
        connection = original_get_connection()
        with barrier_gate:
            connection_calls["count"] += 1
            call_number = connection_calls["count"]
        if call_number <= 8:
            # Force the eight first-round scans to start simultaneously.
            connection_barrier.wait(timeout=30)
        return connection

    def claim_batch():
        with app.app_context():
            return claim_outbox_batch(batch_size=10, channel="IN_APP")

    batch_ids = []
    monkeypatch.setattr(notifications, "get_connection", synchronized_connection)
    try:
        for _round in range(12):
            with ThreadPoolExecutor(max_workers=8) as executor:
                futures = [executor.submit(claim_batch) for _ in range(8)]
                batches = [future.result(timeout=90) for future in futures]
            for batch in batches:
                if batch:
                    batch_ids.append({int(row["outbox_id"]) for row in batch})
            if own_ids <= set().union(*batch_ids):
                break
    finally:
        monkeypatch.setattr(notifications, "get_connection", original_get_connection)

    claimed_ids = set().union(*batch_ids)
    assert own_ids <= claimed_ids, (
        f"rows never claimed: {sorted(own_ids - claimed_ids)}"
    )
    # No row — this test's or another test's — may ever be claimed twice.
    for index, first in enumerate(batch_ids):
        for second in batch_ids[index + 1:]:
            assert first.isdisjoint(second)

    connection = original_get_connection()
    cursor = connection.cursor()
    try:
        placeholders = ",".join(["%s"] * len(own_ids))
        cursor.execute(
            f"""SELECT COUNT(*) FROM notification_outbox
                WHERE outbox_id IN ({placeholders}) AND delivery_status='PROCESSING'""",
            tuple(sorted(own_ids)),
        )
        assert cursor.fetchone()[0] == 80
    finally:
        cursor.close()
        connection.close()

def test_outbox_default_available_at_is_utc_under_non_utc_session(notification_fixture):
    """The schema default must produce UTC availability even in a +05:00 session."""
    from itoms.db.connection import get_connection

    employee_id = notification_fixture["employee_id"]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SET @@session.time_zone='+05:00'")
        cursor.execute(
            """INSERT INTO notifications (recipient_employee_id,notification_type,title,body)
               VALUES (%s,'TZ_DEFAULT_TEST','tz default','body')""",
            (employee_id,),
        )
        notification_id = int(cursor.lastrowid)
        cursor.execute(
            "INSERT INTO notification_outbox (notification_id,channel) VALUES (%s,'IN_APP')",
            (notification_id,),
        )
        cursor.execute(
            """SELECT available_at, UTC_TIMESTAMP(),
                TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(), NOW())
               FROM notification_outbox WHERE notification_id=%s""",
            (notification_id,),
        )
        # On a non-UTC server the old DEFAULT CURRENT_TIMESTAMP stored a value
        # hours away from UTC_TIMESTAMP(); the default must land on UTC instead.
        available_at, utc_now, _session_offset = cursor.fetchone()
        assert abs((available_at - utc_now).total_seconds()) <= 2
        connection.commit()
    finally:
        cursor.close()
        connection.close()


def test_future_retry_timestamps_stay_not_due_until_their_utc_time(
    notification_fixture,
):
    """A failed delivery's retry must wait its full UTC delay and then claim."""
    from itoms.db.connection import get_connection
    from itoms.services.notifications import (
        claim_outbox_batch, complete_outbox_item, create_notification,
    )

    employee_id = notification_fixture["employee_id"]
    notification_id = create_notification(
        actor_employee_id=employee_id, recipient_employee_id=employee_id,
        notification_type="TZ_RETRY_TEST", title="Retry delay test",
        body="Retry must stay unavailable until its scheduled UTC time.",
        channels=("IN_APP",),
    )
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """SELECT outbox_id FROM notification_outbox
               WHERE notification_id=%s AND channel='IN_APP'""",
            (notification_id,),
        )
        outbox_id = int(cursor.fetchone()[0])
    finally:
        cursor.close()
        connection.close()

    claimed = claim_outbox_batch(batch_size=100)
    assert outbox_id in {int(row["outbox_id"]) for row in claimed}
    complete_outbox_item(outbox_id=outbox_id, success=False, error="simulated")

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """SELECT delivery_status,
                TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(), available_at)
               FROM notification_outbox WHERE outbox_id=%s""",
            (outbox_id,),
        )
        status, seconds_until_due = cursor.fetchone()
        assert status == "PENDING"
        assert 20 <= seconds_until_due <= 40  # attempt 1 backoff is 30 seconds
    finally:
        cursor.close()
        connection.close()

    assert outbox_id not in {
        int(row["outbox_id"]) for row in claim_outbox_batch(batch_size=100)
    }

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE notification_outbox SET available_at=UTC_TIMESTAMP() WHERE outbox_id=%s",
            (outbox_id,),
        )
        connection.commit()
    finally:
        cursor.close()
        connection.close()

    cursor_connection = get_connection()
    cursor = cursor_connection.cursor()
    try:
        cursor.execute("SET @@session.time_zone='+05:00'")
        cursor.execute(
            """SELECT outbox_id FROM notification_outbox
               WHERE delivery_status='PENDING' AND channel='IN_APP'
                 AND available_at<=UTC_TIMESTAMP() FOR UPDATE SKIP LOCKED""",
        )
        assert outbox_id in {int(row[0]) for row in cursor.fetchall()}
    finally:
        cursor_connection.rollback()
        cursor.close()
        cursor_connection.close()


def test_due_classification_is_identical_under_utc_and_non_utc_sessions(
    notification_fixture,
):
    """Switching session timezone must not change which rows are due."""
    from itoms.db.connection import get_connection

    employee_id = notification_fixture["employee_id"]
    connection = get_connection()
    cursor = connection.cursor()
    created = []
    try:
        for label, delta in (("past", -600), ("future", 3600)):
            cursor.execute(
                """INSERT INTO notifications
                   (recipient_employee_id,notification_type,title,body)
                   VALUES (%s,'TZ_DUE_TEST',%s,'body')""",
                (employee_id, f"due {label}"),
            )
            notification_id = int(cursor.lastrowid)
            cursor.execute(
                """INSERT INTO notification_outbox
                   (notification_id,channel,available_at)
                   VALUES (%s,'IN_APP',DATE_ADD(UTC_TIMESTAMP(),INTERVAL %s SECOND))""",
                (notification_id, delta),
            )
            created.append(int(cursor.lastrowid))
        connection.commit()

        due_results = {}
        for zone in ("+00:00", "+05:00"):
            probe = get_connection()
            probe_cursor = probe.cursor()
            try:
                probe_cursor.execute("SET @@session.time_zone=%s", (zone,))
                probe_cursor.execute(
                    """SELECT outbox_id FROM notification_outbox
                       WHERE outbox_id IN (%s,%s)
                         AND delivery_status='PENDING' AND channel='IN_APP'
                         AND available_at<=UTC_TIMESTAMP()""",
                    tuple(created),
                )
                due_results[zone] = sorted(int(row[0]) for row in probe_cursor.fetchall())
            finally:
                probe_cursor.close()
                probe.close()
        assert due_results["+00:00"] == due_results["+05:00"] == [created[0]]
    finally:
        placeholders = ",".join(["%s"] * len(created))
        if created:
            cursor.execute(
                f"DELETE FROM notification_outbox WHERE outbox_id IN ({placeholders})",
                tuple(created),
            )
        cursor.execute(
            "DELETE FROM notifications WHERE notification_type='TZ_DUE_TEST' AND recipient_employee_id=%s",
            (employee_id,),
        )
        connection.commit()
        cursor.close()
        connection.close()


def test_utc_default_migration_is_repeatable_and_preserves_stored_values(notification_fixture):
    """Re-applying the ALTER changes only the default; existing rows are intact."""
    from pathlib import Path

    from itoms.db.connection import get_connection

    statement = (
        Path(__file__).resolve().parents[2]
        / "itoms" / "db" / "migrations" / "versions"
        / "045_notification_outbox_utc_default.sql"
    ).read_text(encoding="utf-8").split(";", 1)[0].strip()
    employee_id = notification_fixture["employee_id"]
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """INSERT INTO notifications
               (recipient_employee_id,notification_type,title,body)
               VALUES (%s,'TZ_MIGRATION_TEST','preservation','body')""",
            (employee_id,),
        )
        notification_id = int(cursor.lastrowid)
        cursor.execute(
            """INSERT INTO notification_outbox
               (notification_id,channel,available_at)
               VALUES (%s,'IN_APP',DATE_ADD(UTC_TIMESTAMP(),INTERVAL 3600 SECOND))""",
            (notification_id,),
        )
        outbox_id = int(cursor.lastrowid)
        connection.commit()
        cursor.execute(
            "SELECT available_at FROM notification_outbox WHERE outbox_id=%s",
            (outbox_id,),
        )
        scheduled_before = cursor.fetchone()[0]
        cursor.execute(statement)
        cursor.execute(
            "SELECT available_at FROM notification_outbox WHERE outbox_id=%s",
            (outbox_id,),
        )
        assert cursor.fetchone()[0] == scheduled_before
        connection.commit()
        cursor.execute(
            "DELETE FROM notification_outbox WHERE outbox_id=%s", (outbox_id,),
        )
        cursor.execute(
            "DELETE FROM notifications WHERE notification_id=%s", (notification_id,),
        )
        connection.commit()
        cursor.execute("SHOW CREATE TABLE notification_outbox")
        assert "utc_timestamp()" in str(cursor.fetchone()[1]).lower()
    finally:
        cursor.close()
        connection.close()


def test_concurrent_stale_outbox_recovery_processes_each_claim_once(
    notification_fixture, monkeypatch,
):
    """Four recovery workers must partition stale claims without duplicate attempts."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from flask import current_app
    from itoms.db.connection import get_connection
    from itoms.services import notifications
    from itoms.services.notifications import create_notification, recover_stale_outbox

    employee_id = notification_fixture["employee_id"]
    app = current_app._get_current_object()
    for index in range(40):
        create_notification(
            actor_employee_id=employee_id,
            recipient_employee_id=employee_id,
            notification_type="OUTBOX_RECOVERY_CONCURRENCY",
            title=f"Stale recovery item {index}",
            body="Concurrent recovery must increment each attempt only once.",
            channels=("IN_APP",),
        )

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """SELECT o.outbox_id
               FROM notification_outbox o
               JOIN notifications n ON n.notification_id=o.notification_id
               WHERE n.recipient_employee_id=%s
                 AND n.notification_type='OUTBOX_RECOVERY_CONCURRENCY'
               ORDER BY o.outbox_id""",
            (employee_id,),
        )
        outbox_ids = [int(row[0]) for row in cursor.fetchall()]
        assert len(outbox_ids) == 40
        placeholders = ",".join(["%s"] * len(outbox_ids))
        cursor.execute(
            f"""UPDATE notification_outbox
                SET delivery_status='PROCESSING',
                    locked_at=DATE_SUB(UTC_TIMESTAMP(), INTERVAL 600 SECOND),
                    attempt_count=0
                WHERE outbox_id IN ({placeholders})""",
            tuple(outbox_ids),
        )
        assert cursor.rowcount == 40
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    recovery_barrier = Barrier(4)
    original_get_connection = notifications.get_connection

    def synchronized_connection():
        connection = original_get_connection()
        recovery_barrier.wait(timeout=20)
        return connection

    def recover_batch():
        with app.app_context():
            return recover_stale_outbox(
                stale_after_seconds=300, max_attempts=8, batch_size=10,
            )

    try:
        monkeypatch.setattr(notifications, "get_connection", synchronized_connection)
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(recover_batch) for _ in range(4)]
            results = [future.result(timeout=60) for future in futures]
        assert results == [{"recovered": 10, "dead_lettered": 0}] * 4

        connection = get_connection()
        cursor = connection.cursor()
        try:
            placeholders = ",".join(["%s"] * len(outbox_ids))
            cursor.execute(
                f"""SELECT delivery_status,attempt_count,locked_at,last_error
                    FROM notification_outbox
                    WHERE outbox_id IN ({placeholders})""",
                tuple(outbox_ids),
            )
            rows = cursor.fetchall()
            assert len(rows) == 40
            assert all(
                status == "PENDING"
                and attempt_count == 1
                and locked_at is None
                and last_error == "Recovered stale worker claim"
                for status, attempt_count, locked_at, last_error in rows
            )
            cursor.execute(
                f"""SELECT COUNT(*) FROM audit_events
                    WHERE event_key='NOTIFICATION_OUTBOX_RECOVERED'
                      AND target_type='notification_outbox'
                      AND target_id IN ({",".join(["%s"] * len(outbox_ids))})""",
                tuple(str(outbox_id) for outbox_id in outbox_ids),
            )
            assert cursor.fetchone()[0] == 40
        finally:
            cursor.close()
            connection.close()
    finally:
        monkeypatch.setattr(notifications, "get_connection", original_get_connection)
        # Recovery audit rows have a NULL actor; remove them even if a worker
        # or assertion fails so the shared fixture leaves no persistent data.
        cleanup = original_get_connection()
        cursor = cleanup.cursor()
        try:
            placeholders = ",".join(["%s"] * len(outbox_ids))
            cursor.execute(
                f"""DELETE FROM audit_events
                    WHERE event_key='NOTIFICATION_OUTBOX_RECOVERED'
                      AND target_type='notification_outbox'
                      AND target_id IN ({placeholders})""",
                tuple(str(outbox_id) for outbox_id in outbox_ids),
            )
            cleanup.commit()
        except Exception:
            cleanup.rollback()
            raise
        finally:
            cursor.close()
            cleanup.close()
