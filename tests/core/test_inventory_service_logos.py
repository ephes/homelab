import os
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError, connection

from apps.core.management.commands import inventory_service_logos
from apps.core.models import Service


@pytest.fixture
def logo_directory(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    directory = tmp_path / "services" / "logos"
    directory.mkdir(parents=True)
    (directory / "partial.svg").write_bytes(b"<svg")
    return directory


def test_inventory_refuses_to_report_when_scan_limit_is_exceeded(logo_directory, monkeypatch):
    (logo_directory / "second.svg").touch()
    monkeypatch.setattr(inventory_service_logos, "MAX_ENTRIES", 1)
    output = StringIO()

    with pytest.raises(CommandError, match="inventory incomplete: more than 1 storage entries"):
        call_command("inventory_service_logos", stdout=output)

    assert output.getvalue() == ""


@pytest.mark.parametrize(
    ("limit", "diagnostic"),
    [(1, "more than 1 storage entries"), (2, "directory close failed")],
)
def test_inventory_reports_scan_error_before_close_error(logo_directory, monkeypatch, limit, diagnostic):
    (logo_directory / "second.svg").touch()
    monkeypatch.setattr(inventory_service_logos, "MAX_ENTRIES", limit)
    directory_stat = logo_directory.stat()
    real_close = os.close
    closed = []
    output = StringIO()

    def fail_directory_close(descriptor):
        is_inventory_directory = os.path.samestat(directory_stat, os.fstat(descriptor))
        real_close(descriptor)
        if is_inventory_directory:
            closed.append(descriptor)
            raise OSError("directory close failed")

    monkeypatch.setattr(os, "close", fail_directory_close)
    with pytest.raises(CommandError, match=f"inventory incomplete: {diagnostic}"):
        call_command("inventory_service_logos", stdout=output)

    assert len(closed) == 1
    assert output.getvalue() == ""


def test_inventory_refuses_to_report_when_storage_is_unreadable(logo_directory):
    # A non-directory at the configured storage prefix causes a real scan error.
    (logo_directory / "partial.svg").unlink()
    logo_directory.rmdir()
    logo_directory.touch()
    output = StringIO()

    with pytest.raises(CommandError, match="inventory incomplete"):
        call_command("inventory_service_logos", stdout=output)

    assert output.getvalue() == ""


def test_inventory_refuses_to_report_when_reference_lookup_fails(db, logo_directory):
    (logo_directory / "second.svg").touch()
    lookups = []
    output = StringIO()

    def fail_lookup(execute, sql, params, many, context):
        if sql.startswith("SELECT DISTINCT"):
            lookups.append(params)
            raise DatabaseError("reference lookup failed")
        return execute(sql, params, many, context)

    with connection.execute_wrapper(fail_lookup), pytest.raises(CommandError, match="reference lookup failed"):
        call_command("inventory_service_logos", stdout=output)

    assert len(lookups) == 1
    assert output.getvalue() == ""


def test_inventory_reads_prefix_references_in_one_query(db, logo_directory):
    # More files than any reasonable IN-list batch, still one reference query.
    for name in ["first.svg", "second.svg", "third.svg", *(f"extra-{index:03}.svg" for index in range(600))]:
        (logo_directory / name).touch()
    Service.objects.create(name="First", logo_file="services/logos/first.svg")
    Service.objects.create(name="Third", logo_file="services/logos/third.svg")
    Service.objects.create(name="Without logo")
    lookups = []
    output = StringIO()

    def record_lookup(execute, sql, params, many, context):
        if "core_service" in sql:
            lookups.append(sql)
        return execute(sql, params, many, context)

    with connection.execute_wrapper(record_lookup):
        call_command("inventory_service_logos", stdout=output)

    # A single statement sees one database snapshot on every backend.
    assert len(lookups) == 1
    lines = output.getvalue().splitlines()
    reported = [line.split(" age_seconds=")[0] for line in lines[:-1]]
    assert '"services/logos/first.svg"' not in reported
    assert '"services/logos/third.svg"' not in reported
    assert reported[-2:] == ['"services/logos/partial.svg"', '"services/logos/second.svg"']
    assert lines[-1] == "602 of 604 service logo files unreferenced on default."


def test_inventory_continues_when_a_file_disappears_before_stat(db, logo_directory, monkeypatch):
    partial = logo_directory / "partial.svg"
    (logo_directory / "orphan.svg").touch()
    real_scandir = os.scandir
    directory_stat = logo_directory.stat()
    output = StringIO()

    class RetiringScan:
        def __init__(self, entries):
            self.entries = entries

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.entries.close()

        def __iter__(self):
            for entry in self.entries:
                if entry.name == partial.name:
                    partial.unlink()
                yield entry

    def scandir(path):
        entries = real_scandir(path)
        if isinstance(path, int) and os.path.samestat(os.fstat(path), directory_stat):
            return RetiringScan(entries)
        return entries

    monkeypatch.setattr(os, "scandir", scandir)
    call_command("inventory_service_logos", stdout=output)

    reported, summary = output.getvalue().splitlines()
    assert reported.startswith('"services/logos/orphan.svg" age_seconds=')
    assert summary == "1 of 1 service logo files unreferenced on default."
    assert not partial.exists()


def test_inventory_continues_when_a_queued_directory_disappears(db, logo_directory, monkeypatch):
    vanishing = logo_directory / "vanishing"
    vanishing.mkdir()
    real_open = os.open
    output = StringIO()

    def open_directory(path, flags, *args, **kwargs):
        if path == vanishing:
            vanishing.rmdir()
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", open_directory)
    call_command("inventory_service_logos", stdout=output)

    reported, summary = output.getvalue().splitlines()
    assert reported.startswith('"services/logos/partial.svg" age_seconds=')
    assert summary == "1 of 1 service logo files unreferenced on default."
    assert not vanishing.exists()


def test_inventory_refuses_to_report_when_a_queued_directory_is_unreadable(logo_directory, monkeypatch):
    unreadable = logo_directory / "unreadable"
    unreadable.mkdir()
    real_open = os.open
    output = StringIO()

    def open_directory(path, flags, *args, **kwargs):
        if path == unreadable:
            raise PermissionError("cannot read queued directory")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", open_directory)
    with pytest.raises(CommandError, match="inventory incomplete: cannot read queued directory"):
        call_command("inventory_service_logos", stdout=output)

    assert output.getvalue() == ""


def test_inventory_refuses_to_report_when_a_queued_directory_is_replaced(db, logo_directory, monkeypatch):
    child = logo_directory / "child"
    child.mkdir()
    retired = logo_directory.parent / "retired"
    incoming = logo_directory.parent / "incoming"
    incoming.mkdir()
    (incoming / "incoming.svg").touch()
    real_open = os.open
    output = StringIO()

    def open_directory(path, flags, *args, **kwargs):
        if path == child:
            child.rename(retired)
            incoming.rename(child)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", open_directory)
    with pytest.raises(CommandError, match="inventory incomplete: queued directory changed: .*child"):
        call_command("inventory_service_logos", stdout=output)

    assert output.getvalue() == ""
    assert (child / "incoming.svg").is_file()
    assert retired.is_dir()


def test_inventory_reports_nested_files_with_their_full_storage_key(db, logo_directory):
    nested = logo_directory / "child" / "nested"
    nested.mkdir(parents=True)
    (nested / "orphan.svg").touch()
    output = StringIO()

    call_command("inventory_service_logos", stdout=output)

    first, second, summary = output.getvalue().splitlines()
    assert first.startswith('"services/logos/child/nested/orphan.svg" age_seconds=')
    assert second.startswith('"services/logos/partial.svg" age_seconds=')
    assert summary == "2 of 2 service logo files unreferenced on default."
