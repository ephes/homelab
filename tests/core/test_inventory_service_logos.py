import json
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


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"format": "json"},
        {"format": "json", "min_age": 0},
        {"include_missing": True, "format": "json"},
        {"fail_on_missing": True, "format": "json"},
    ],
)
def test_inventory_refuses_to_report_when_storage_is_unreadable(logo_directory, options):
    # A non-directory at the configured storage prefix causes a real scan error.
    (logo_directory / "partial.svg").unlink()
    logo_directory.rmdir()
    logo_directory.touch()
    output = StringIO()

    with pytest.raises(CommandError, match="inventory incomplete") as error:
        call_command("inventory_service_logos", stdout=output, **options)

    assert error.value.returncode == 1
    assert output.getvalue() == ""


@pytest.mark.parametrize("options", [{}, {"format": "json"}])
def test_inventory_refuses_to_report_when_reference_lookup_fails(db, logo_directory, options):
    (logo_directory / "second.svg").touch()
    lookups = []
    output = StringIO()

    def fail_lookup(execute, sql, params, many, context):
        if "core_service" in sql:
            lookups.append(params)
            raise DatabaseError("reference lookup failed")
        return execute(sql, params, many, context)

    with connection.execute_wrapper(fail_lookup), pytest.raises(CommandError, match="reference lookup failed"):
        call_command("inventory_service_logos", stdout=output, **options)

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
    # Exact matching happens in Python; SQL DISTINCT could merge keys under a collation.
    assert "DISTINCT" not in lookups[0]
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


@pytest.fixture
def aged_logos(db, logo_directory, monkeypatch):
    # Fixed clock: ages are 99, 100 and 101 seconds; "referenced.svg" is in use.
    monkeypatch.setattr(inventory_service_logos, "time", lambda: 10_000)
    (logo_directory / "partial.svg").unlink()
    for name, age in [("young.svg", 99), ("boundary.svg", 100), ("old.svg", 101), ("referenced.svg", 500)]:
        path = logo_directory / name
        path.touch()
        os.utime(path, (10_000 - age, 10_000 - age))
    Service.objects.create(name="Referenced", logo_file="services/logos/referenced.svg")


def test_inventory_default_text_lists_every_unreferenced_file(aged_logos):
    output = StringIO()

    call_command("inventory_service_logos", stdout=output)

    assert output.getvalue().splitlines() == [
        '"services/logos/boundary.svg" age_seconds=100',
        '"services/logos/old.svg" age_seconds=101',
        '"services/logos/young.svg" age_seconds=99',
        "3 of 4 service logo files unreferenced on default.",
    ]


def test_inventory_min_age_includes_the_exact_boundary(aged_logos):
    output = StringIO()

    call_command("inventory_service_logos", "--min-age", "100", stdout=output)

    assert output.getvalue().splitlines() == [
        '"services/logos/boundary.svg" age_seconds=100',
        '"services/logos/old.svg" age_seconds=101',
        "3 of 4 service logo files unreferenced on default; 2 at least 100 seconds old.",
    ]


def test_inventory_json_reports_counts_and_filtered_files(aged_logos):
    output = StringIO()

    call_command("inventory_service_logos", "--format", "json", "--min-age", "100", stdout=output)

    assert json.loads(output.getvalue()) == {
        "databases": ["default"],
        "min_age_seconds": 100,
        "total": 4,
        "unreferenced": 3,
        "reported": 2,
        "files": [
            {"name": "services/logos/boundary.svg", "age_seconds": 100},
            {"name": "services/logos/old.svg", "age_seconds": 101},
        ],
    }


def test_inventory_json_without_filter_reports_every_unreferenced_file(aged_logos):
    output = StringIO()

    call_command("inventory_service_logos", "--format", "json", stdout=output)

    payload = json.loads(output.getvalue())
    assert payload["min_age_seconds"] is None
    assert (payload["total"], payload["unreferenced"], payload["reported"]) == (4, 3, 3)
    assert [entry["name"] for entry in payload["files"]] == [
        "services/logos/boundary.svg",
        "services/logos/old.svg",
        "services/logos/young.svg",
    ]


@pytest.mark.parametrize("options", [{}, {"min_age": 0}])
def test_inventory_reports_an_empty_storage(db, logo_directory, options):
    (logo_directory / "partial.svg").unlink()
    text, data = StringIO(), StringIO()

    call_command("inventory_service_logos", stdout=text, **options)
    call_command("inventory_service_logos", format="json", stdout=data, **options)

    summary = "0 of 0 service logo files unreferenced on default"
    if options:
        summary += "; 0 at least 0 seconds old"
    assert text.getvalue().splitlines() == [f"{summary}."]
    # No file was scanned, so no database was queried.
    assert json.loads(data.getvalue()) == {
        "databases": [],
        "min_age_seconds": options.get("min_age"),
        "total": 0,
        "unreferenced": 0,
        "reported": 0,
        "files": [],
    }


def test_inventory_reports_when_the_filter_leaves_no_file(aged_logos):
    text, data = StringIO(), StringIO()

    call_command("inventory_service_logos", "--min-age", "102", stdout=text)
    call_command("inventory_service_logos", "--min-age", "102", "--format", "json", stdout=data)

    assert text.getvalue().splitlines() == [
        "3 of 4 service logo files unreferenced on default; 0 at least 102 seconds old."
    ]
    payload = json.loads(data.getvalue())
    assert (payload["unreferenced"], payload["reported"], payload["files"]) == (3, 0, [])


@pytest.mark.parametrize(
    ("args", "options", "option"),
    [
        (["--min-age", "-1"], {}, "--min-age"),
        (["--min-age", "ten"], {}, "--min-age"),
        (["--min-age", "1.5"], {}, "--min-age"),
        (["--format", "yaml"], {}, "--format"),
        ([], {"min_age": -1}, "--min-age"),
        ([], {"min_age": 1.5}, "--min-age"),
        ([], {"min_age": "10"}, "--min-age"),
        ([], {"min_age": True}, "--min-age"),
        ([], {"format": "yaml"}, "--format"),
    ],
)
def test_inventory_rejects_invalid_options_before_scanning(logo_directory, monkeypatch, args, options, option):
    scans = []
    monkeypatch.setattr(inventory_service_logos, "_file_mtimes", lambda *scan: scans.append(scan))
    output = StringIO()

    with pytest.raises(CommandError, match=option):
        call_command("inventory_service_logos", *args, stdout=output, **options)

    assert scans == []
    assert output.getvalue() == ""


class UnconfiguredWriterRouter:
    def db_for_write(self, model, **hints):
        return "retired" if model is Service else None


@pytest.mark.parametrize("empty", [False, True])
@pytest.mark.parametrize("options", [{}, {"format": "json"}])
def test_inventory_refuses_to_report_when_the_writer_is_not_configured(db, logo_directory, settings, options, empty):
    if empty:
        (logo_directory / "partial.svg").unlink()
    settings.DATABASE_ROUTERS = [UnconfiguredWriterRouter()]
    output = StringIO()

    with pytest.raises(CommandError, match="inventory incomplete: write database 'retired' is not configured"):
        call_command("inventory_service_logos", stdout=output, **options)

    assert output.getvalue() == ""


def test_inventory_after_restore_reads_references_even_with_empty_storage(db, logo_directory):
    (logo_directory / "partial.svg").unlink()
    key = "services/logos/shared.svg"
    Service.objects.create(name="First", logo_file=key)
    Service.objects.create(name="Second", logo_file=key)
    Service.objects.create(name="Other prefix", logo_file="Services/logos/other.svg")
    text, data = StringIO(), StringIO()
    args = ["--include-missing", "--min-age", "86400"]

    call_command("inventory_service_logos", *args, stdout=text)
    call_command("inventory_service_logos", *args, "--format", "json", stdout=data)

    assert text.getvalue().splitlines() == [
        f'missing "{key}"',
        "0 of 0 service logo files unreferenced on default; 0 at least 86400 seconds old.",
        "Missing referenced service logo keys: 1.",
    ]
    assert json.loads(data.getvalue()) == {
        "databases": ["default"],
        "min_age_seconds": 86400,
        "total": 0,
        "unreferenced": 0,
        "reported": 0,
        "files": [],
        "missing": 1,
        "missing_files": [key],
    }


def test_fail_on_missing_accepts_intact_and_orphan_only_files(db, logo_directory):
    key = "services/logos/partial.svg"
    Service.objects.create(name="Intact", logo_file=key)
    for expected_orphans in ([], ["services/logos/orphan.svg"]):
        if expected_orphans:
            (logo_directory / "orphan.svg").touch()
        output = StringIO()
        call_command("inventory_service_logos", "--fail-on-missing", "--format", "json", stdout=output)
        report = json.loads(output.getvalue())
        assert report["missing"] == 0
        assert [item["name"] for item in report["files"]] == expected_orphans


@pytest.mark.parametrize("output_format", ["text", "json"])
def test_fail_on_missing_reports_before_signalling(db, logo_directory, output_format):
    (logo_directory / "partial.svg").unlink()
    key = "services/logos/lost.svg"
    Service.objects.create(name="Lost", logo_file=key)
    output = StringIO()
    with pytest.raises(CommandError) as error:
        call_command("inventory_service_logos", "--fail-on-missing", "--format", output_format, stdout=output)
    assert error.value.returncode == 3
    if output_format == "json":
        assert json.loads(output.getvalue()) == {
            "databases": ["default"],
            "min_age_seconds": None,
            "total": 0,
            "unreferenced": 0,
            "reported": 0,
            "files": [],
            "missing": 1,
            "missing_files": [key],
        }
    else:
        assert output.getvalue().splitlines() == [
            f'missing "{key}"',
            "0 of 0 service logo files unreferenced on default.",
            "Missing referenced service logo keys: 1.",
        ]
