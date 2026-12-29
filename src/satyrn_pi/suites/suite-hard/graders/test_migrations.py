"""The database of the Hard suite: the migrations its `data.db` should carry.

Re-earned from the pinned source at `0e4a9b68`. These checks read `data.db` by relative path,
which is why the grading run's working directory is the workspace. They assume the
migrations have been applied by whatever the workspace does at startup, and collection
imports `_contract` — and so the client's lifespan — before any of them runs.

The re-run check uses the workspace's own interpreter rather than the source's
`uv run --frozen …`, which can resolve or fetch: a graded run must not hang on a network.
"""

import sqlite3
import subprocess
import sys


def _connect():
    return sqlite3.connect("data.db")


def _rows(query: str) -> list:
    con = _connect()
    try:
        return list(con.execute(query))
    finally:
        con.close()


def test_all_migrations_are_recorded():
    rows = _rows(
        "select name from _sqlite_migrations where migration_set = 'agentclinic' order by id"
    )
    assert [row[0] for row in rows] == [
        "add_tickets_status_archived_index",
        "backfill_resolved_at",
        "create_open_tickets_view",
        "add_tickets_note",
    ]


def test_index_exists():
    names = {row[0] for row in _rows("select name from sqlite_master where type = 'index'")}
    assert "idx_tickets_status_archived" in names


def test_resolved_at_is_backfilled():
    rows = _rows("select resolved_at from tickets where status = 'resolved'")
    assert rows and all(row[0] == "2026-01-03T00:00:00" for row in rows)


def test_open_tickets_view():
    rows = _rows("select id, status, archived_at from open_tickets")
    assert all(status == "open" and archived is None for _, status, archived in rows)


def test_note_column():
    columns = [row[1] for row in _rows("pragma table_info(tickets)")]
    assert "note" in columns


def test_rerunning_migrations_is_a_noop():
    before = _rows("select id, name from _sqlite_migrations order by id")
    subprocess.run(
        [sys.executable, "-m", "sqlite_utils", "migrate", "data.db"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert _rows("select id, name from _sqlite_migrations order by id") == before
