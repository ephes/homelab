"""Steer overlapping requests by what they did, never by how long it took."""

import sqlite3
from contextlib import closing

import pytest
from django.db import connection


def wait_for(event, request):
    """Wait until ``request`` (a future) sets ``event``; fail if it ends without doing so.

    There is no deadline: a loaded host only makes this slower. A request cannot hang
    on the database, because SQLite gives up a lock after the lane's busy timeout.
    """
    while not event.wait(0.02):
        if request.done() and not event.is_set():
            pytest.fail(f"request ended early with {request.result()!r}")


def assert_write_lock_is_held():
    """Another connection is refused the write lock at once."""
    with closing(sqlite3.connect(connection.settings_dict["NAME"], timeout=0, isolation_level=None)) as probe:
        with pytest.raises(sqlite3.OperationalError, match="database is locked"):
            probe.execute("BEGIN IMMEDIATE")
