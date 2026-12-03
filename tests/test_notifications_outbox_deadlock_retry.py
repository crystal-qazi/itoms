"""Regression tests for outbox claim deadlock retry (Phase C CI verification).

MySQL 8.4 can raise InnoDB deadlock errors (errno 1213) on concurrent
FOR UPDATE SKIP LOCKED scans of the same secondary-index range. claim_outbox_batch
must restart the idempotent transaction a bounded number of times and must not
mask any other database error.
"""
from __future__ import annotations

import pytest

from itoms.services import notifications


class DeadlockError(Exception):
    def __init__(self):
        super().__init__("Deadlock found when trying to get lock; try restarting transaction")
        self.errno = 1213
        self.sqlstate = "40001"


class OtherDbError(Exception):
    def __init__(self):
        super().__init__("Table not found")
        self.errno = 1146


class _FakeCursor:
    def __init__(self, connection):
        self._connection = connection

    def execute(self, sql, params=None):
        if sql.lstrip().upper().startswith("SELECT"):
            self._connection.run_select()
        else:
            self._connection.stats["updates"] += 1

    def fetchall(self):
        return [{"outbox_id": 7, "notification_id": 1, "channel": "IN_APP", "attempt_count": 0}]

    def close(self):
        pass


class _FakeConnection:
    def __init__(self, outcomes, stats):
        self._outcomes = outcomes
        self.stats = stats

    def run_select(self):
        self.stats["selects"] += 1
        outcome = self._outcomes.pop(0)
        if outcome == "deadlock":
            self.stats["deadlocks"] += 1
            raise DeadlockError()
        if outcome == "error":
            raise OtherDbError()

    def cursor(self, dictionary=False):
        return _FakeCursor(self)

    def commit(self):
        self.stats["commits"] += 1

    def rollback(self):
        self.stats["rollbacks"] += 1

    def close(self):
        self.stats["closes"] += 1


@pytest.fixture()
def stats(monkeypatch):
    counters = {"selects": 0, "updates": 0, "commits": 0, "rollbacks": 0,
                "closes": 0, "deadlocks": 0, "connections": 0, "sleeps": 0}
    monkeypatch.setattr(notifications.time, "sleep", lambda _s: counters.__setitem__(
        "sleeps", counters["sleeps"] + 1))
    return counters


def _install_outcomes(monkeypatch, stats, outcomes):
    def fake_get_connection():
        stats["connections"] += 1
        return _FakeConnection(outcomes, stats)

    monkeypatch.setattr(notifications, "get_connection", fake_get_connection)


def test_deadlock_on_first_attempt_is_retried_then_claims(monkeypatch, stats):
    _install_outcomes(monkeypatch, stats, ["deadlock", "rows"])

    rows = notifications.claim_outbox_batch(batch_size=10, channel="IN_APP")

    assert rows and rows[0]["outbox_id"] == 7
    assert stats["deadlocks"] == 1
    # The retry must reuse the same connection (no reconnect storm, and the
    # MySQL integration test's connection barrier expects one connection).
    assert stats["connections"] == 1
    assert stats["rollbacks"] == 1  # deadlocked transaction rolled back
    assert stats["commits"] == 1    # retry committed
    assert stats["sleeps"] == 1     # bounded backoff between attempts
    assert stats["closes"] == 1


def test_non_deadlock_database_error_is_not_retried(monkeypatch, stats):
    _install_outcomes(monkeypatch, stats, ["error"])

    with pytest.raises(OtherDbError):
        notifications.claim_outbox_batch(batch_size=10, channel="IN_APP")

    assert stats["connections"] == 1
    assert stats["rollbacks"] == 1
    assert stats["commits"] == 0
    assert stats["sleeps"] == 0


def test_repeated_deadlocks_are_bounded_and_then_raised(monkeypatch, stats):
    _install_outcomes(monkeypatch, stats, ["deadlock"] * 4)

    with pytest.raises(DeadlockError):
        notifications.claim_outbox_batch(batch_size=10, channel="IN_APP")

    # 1 initial attempt + 3 retries on one connection, then the error surfaces
    # unchanged.
    assert stats["connections"] == 1
    assert stats["selects"] == 4
    assert stats["rollbacks"] == 4
    assert stats["commits"] == 0
    assert stats["sleeps"] == 3
    assert stats["closes"] == 1


def test_invalid_channel_rejected_before_any_connection(monkeypatch, stats):
    _install_outcomes(monkeypatch, stats, [])

    with pytest.raises(notifications.NotificationError):
        notifications.claim_outbox_batch(batch_size=10, channel="SMS")

    assert stats["connections"] == 0
