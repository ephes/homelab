import argparse
import json
import os
import stat
from contextlib import suppress
from pathlib import Path
from time import time

from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connections, router

from apps.core.models import Service

MAX_ENTRIES = 10_000


def _file_mtimes(root: Path, prefix: str) -> dict[str, float]:
    files = {}
    pending = [(root, None)]
    scanned = 0
    while pending:
        directory, expected = pending.pop()
        flags = os.O_RDONLY | os.O_DIRECTORY
        if expected is not None:
            flags |= os.O_NOFOLLOW
        try:
            descriptor = os.open(directory, flags)
        except FileNotFoundError:
            # The root may not exist yet, or a queued subdirectory may have disappeared.
            continue
        try:
            if expected is not None and not os.path.samestat(expected, os.fstat(descriptor)):
                raise CommandError(f"Service logo inventory incomplete: queued directory changed: {directory}")
            # Scan the directory whose identity was checked, even if its path moves again.
            with os.scandir(descriptor) as entries:
                for entry in entries:
                    scanned += 1
                    if scanned > MAX_ENTRIES:
                        raise CommandError(
                            f"Service logo inventory incomplete: more than {MAX_ENTRIES} storage entries"
                        )
                    try:
                        metadata = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        # Admin cleanup can remove a logo after scandir yields it.
                        continue
                    if stat.S_ISDIR(metadata.st_mode):
                        pending.append((directory / entry.name, metadata))
                    elif stat.S_ISREG(metadata.st_mode):
                        name = (directory / entry.name).relative_to(root).as_posix()
                        files[f"{prefix}/{name}"] = metadata.st_mtime
        except BaseException:
            # A close failure must not replace the scan's diagnostic.
            with suppress(OSError):
                os.close(descriptor)
            raise
        else:
            os.close(descriptor)
    return files


def _non_negative_seconds(value: str) -> int:
    try:
        seconds = int(value)
    except ValueError:
        seconds = -1
    if seconds < 0:
        raise argparse.ArgumentTypeError(f"expected a non-negative whole number of seconds, got {value!r}")
    return seconds


class Command(BaseCommand):
    help = "Report unreferenced files in service logo storage without changing files or rows."

    def add_arguments(self, parser):
        parser.add_argument(
            "--min-age",
            type=_non_negative_seconds,
            metavar="SECONDS",
            help="Only list unreferenced files whose age in whole seconds is at least SECONDS.",
        )
        parser.add_argument(
            "--format",
            choices=["text", "json"],
            default="text",
            help="Output format (default: text).",
        )

    def handle(self, *args, **options):
        min_age = options["min_age"]
        field = Service._meta.get_field("logo_file")
        storage = field.storage
        if not isinstance(storage, FileSystemStorage):
            raise CommandError("Service logo inventory incomplete: filesystem storage is required")

        using = router.db_for_write(Service)
        try:
            prefix = field.upload_to.rstrip("/")
            files = _file_mtimes(Path(storage.path(prefix)), prefix)
            unreferenced = set(files)
            checked = [using]
            if files:
                # Admin cleanup keeps a file while any alias that can host
                # Service rows references it, so the report checks the same set.
                # Stream one snapshot per alias and match exact storage keys.
                for alias in connections:
                    if alias != using and not router.allow_migrate_model(alias, Service):
                        continue
                    if alias != using:
                        checked.append(alias)
                    unreferenced.difference_update(
                        Service.objects.using(alias)
                        .filter(logo_file__startswith=f"{prefix}/")
                        .order_by()
                        .values_list("logo_file", flat=True)
                        .distinct()
                        .iterator()
                    )
        except (OSError, DatabaseError) as exc:
            raise CommandError(f"Service logo inventory incomplete: {exc}") from exc

        now = time()
        ages = {name: max(0, int(now - files[name])) for name in sorted(unreferenced)}
        reported = {name: age for name, age in ages.items() if min_age is None or age >= min_age}

        if options["format"] == "json":
            payload = {
                "databases": checked,
                "min_age_seconds": min_age,
                "total": len(files),
                "unreferenced": len(unreferenced),
                "reported": len(reported),
                "files": [{"name": name, "age_seconds": age} for name, age in reported.items()],
            }
            self.stdout.write(json.dumps(payload, indent=2))
            return

        for name, age in reported.items():
            self.stdout.write(f"{json.dumps(name)} age_seconds={age}")
        summary = f"{len(unreferenced)} of {len(files)} service logo files unreferenced on {', '.join(checked)}"
        if min_age is not None:
            summary += f"; {len(reported)} at least {min_age} seconds old"
        self.stdout.write(f"{summary}.")
