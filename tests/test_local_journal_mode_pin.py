"""Local pin: ``database.journal_mode`` must be honoured for lcm.db.

Upstream ``configure_connection`` runs ``PRAGMA journal_mode=WAL``
unconditionally, so the operator's ``database.journal_mode: delete`` is silently
ignored and the DELETE escape hatch (needed when several processes share
lcm.db on APFS) is unavailable. This test guards the local carry across
rebases.
"""

import sqlite3

import hermes_lcm.db_bootstrap as db_bootstrap


def _journal_mode(tmp_path, monkeypatch, value):
    monkeypatch.setenv("LCM_JOURNAL_MODE", value)
    conn = sqlite3.connect(str(tmp_path / "probe.db"))
    try:
        db_bootstrap.configure_connection(conn)
        return conn.execute("PRAGMA journal_mode").fetchone()[0].lower()
    finally:
        conn.close()


def test_delete_is_honoured(tmp_path, monkeypatch):
    assert _journal_mode(tmp_path, monkeypatch, "delete") == "delete"


def test_wal_is_the_default(tmp_path, monkeypatch):
    assert _journal_mode(tmp_path, monkeypatch, "wal") == "wal"


def test_unknown_value_falls_back_to_wal(tmp_path, monkeypatch):
    assert _journal_mode(tmp_path, monkeypatch, "truncate") == "wal"


def test_wal_database_is_never_live_downgraded(tmp_path, monkeypatch):
    db = tmp_path / "wal.db"
    conn = sqlite3.connect(str(db))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.close()

    monkeypatch.setenv("LCM_JOURNAL_MODE", "delete")
    conn = sqlite3.connect(str(db))
    try:
        db_bootstrap.configure_connection(conn)
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    finally:
        conn.close()
