import os
import stat
from contextlib import suppress
from pathlib import Path

from django.core.files import File
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import router, transaction

from apps.core.logo_storage import write_logo_chunk
from apps.core.models import Service


class NonregularPackagedLogoError(OSError):
    pass


def open_regular_logo(path, flags):
    # A FIFO can block during open, before its descriptor can be checked.
    try:
        fd = os.open(path, flags | os.O_NONBLOCK)
    except OSError as error:
        # Some nonregular files (a Unix socket) fail to open at all.
        try:
            mode = os.stat(path).st_mode
        except OSError:
            raise error from None
        if not stat.S_ISREG(mode):
            raise NonregularPackagedLogoError(path) from error
        raise
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise NonregularPackagedLogoError(path)
    except BaseException:
        os.close(fd)
        raise
    return fd


def packaged_logo(service, filename, warnings):
    if not filename or service.logo_file:
        return None
    path = Path(__file__).parent.parent.parent / "static" / "core" / "logos" / filename
    try:
        return open(path, "rb", opener=open_regular_logo)
    except FileNotFoundError:
        reason = "Missing"
    except NonregularPackagedLogoError:
        reason = "Nonregular"
    warnings.append(f"{reason} packaged logo {filename} for {service.name} (using icon fallback)")
    return None


class Command(BaseCommand):
    help = "Create missing default services and fill missing logos"

    def _default_services(self):
        return [
            {
                "name": "Home Assistant",
                "description": "Smart home automation platform for controlling lights, sensors, and devices",
                "url": "https://homeassistant.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-home",
                "logo_filename": "home-assistant.png",
                "order": 1,
                "category": "Home & Documents",
            },
            {
                "name": "Nyxmon",
                "description": "System monitoring and metrics dashboard for homelab infrastructure",
                "url": "https://nyxmon.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-line",
                "logo_filename": "nyxmon.png",
                "order": 2,
                "category": "Operations",
            },
            {
                "name": "Unifi",
                "description": "Self-hosted network controller for managing WiFi access points and switches",
                "url": "https://unifi.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-network-wired",
                "logo_filename": "unifi.png",
                "order": 3,
                "category": "Operations",
            },
            {
                "name": "Paperless-ngx",
                "description": "Document management system for transforming paper into searchable digital archives",
                "url": "https://paperless.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-file-alt",
                "logo_filename": "paperless.png",
                "order": 4,
                "category": "Home & Documents",
            },
            {
                "name": "FastDeploy",
                "description": "Deployment automation platform for managing web applications via API and web interface",
                "url": "https://deploy.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-rocket",
                "order": 5,
                "category": "Operations",
            },
            {
                "name": "Vaultwarden",
                "description": "Self-hosted password manager compatible with Bitwarden clients",
                "url": "https://vault.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-lock",
                "logo_filename": "vaultwarden.svg",
                "order": 6,
                "category": "Home & Documents",
            },
            {
                "name": "SnappyMail",
                "description": "Self-hosted webmail client for IMAP/SMTP access",
                "url": "https://webmail.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-envelope",
                "logo_filename": "snappymail.svg",
                "order": 7,
                "category": "Mail & Social",
            },
            {
                # MinIO was retired on 2026-11-17; migration 0018 turns its tile
                # into this one. RustFS has no web console, so there is no link.
                "name": "RustFS",
                "description": (
                    "S3-compatible object storage (RustFS on Fractal) for backups and application data. "
                    "S3 API at https://s3.home.xn--wersdrfer-47a.de/ "
                    "(LAN and Tailnet, signed requests only, no web console)"
                ),
                "url": "",
                "icon": "fas fa-database",
                "logo_filename": "rustfs.png",
                "order": 8,
                "category": "Operations",
            },
            {
                "name": "Navidrome",
                "description": "Self-hosted music streaming server (Subsonic-compatible)",
                "url": "https://music.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-music",
                "logo_filename": "navidrome.png",
                "order": 9,
                "category": "Media & Games",
            },
            {
                "name": "Jellyfin",
                "description": "Self-hosted video server for movies, TV, and downloads",
                "url": "https://media.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-film",
                "logo_filename": "jellyfin.svg",
                "order": 10,
                "category": "Media & Games",
            },
            {
                "name": "MeTube",
                "description": "Share-sheet video downloader to Jellyfin (yt-dlp queue)",
                "url": "https://metube.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-cloud-download-alt",
                "order": 11,
                "category": "Media & Games",
            },
            {
                "name": "Minecraft",
                "description": "Java Edition server - Connect at macmini.fritz.box:25565",
                "url": "",
                "icon": "fas fa-cube",
                "logo_filename": "minecraft.png",
                "order": 12,
                "category": "Media & Games",
            },
            {
                "name": "PostfixAdmin",
                "description": "Mail user and alias management for self-hosted email",
                "url": "https://mailadmin.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-users-cog",
                "logo_filename": "postfixadmin.svg",
                "order": 13,
                "category": "Mail & Social",
            },
            {
                "name": "Fractal IPMI",
                "description": "IPMI/BMC management interface for the fractal server",
                "url": "https://asrock.fritz.box/",
                "icon": "fas fa-microchip",
                "logo_filename": "fractal-ipmi.svg",
                "is_active": True,
                "order": 14,
                "category": "Operations",
            },
            {
                "name": "Family Blog CMS",
                "description": "Wagtail admin for the family blog",
                "url": "https://wersdoerfer.de/cms",
                "icon": "fas fa-feather-alt",
                "logo_filename": "wagtail.svg",
                "order": 15,
                "category": "Publishing",
            },
            {
                "name": "Python Podcast CMS",
                "description": "Wagtail admin for python-podcast.de",
                "url": "https://python-podcast.de/cms",
                "icon": "fas fa-podcast",
                "logo_filename": "wagtail.svg",
                "order": 16,
                "category": "Publishing",
            },
            {
                "name": "qBittorrent",
                "description": "BitTorrent client for downloads and seeding",
                "url": "https://torrent.home.wersdörfer.de",
                "icon": "fas fa-magnet",
                "logo_filename": "qbittorrent.svg",
                "order": 17,
                "category": "Media & Games",
            },
            {
                "name": "GoToSocial",
                "description": "Fediverse server (GoToSocial) for python-podcast.de",
                "url": "https://fedi.python-podcast.de/",
                "icon": "fas fa-comment-dots",
                "order": 18,
                "category": "Mail & Social",
            },
            {
                "name": "Mastodon",
                "description": "Mastodon instance for wersdoerfer.de",
                "url": "https://fedi.wersdoerfer.de/",
                "icon": "fab fa-mastodon",
                "order": 19,
                "category": "Mail & Social",
            },
            # Open WebUI, order 20, was retired. Migration 0023 removes its tile.
            {
                "name": "Echoport",
                "description": "Backup orchestration service for SQLite databases and config files",
                "url": "https://echoport.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-cloud-upload-alt",
                "logo_filename": "echoport.svg",
                "order": 21,
                "category": "Operations",
            },
            {
                "name": "OpenClaw",
                "description": "AI automation gateway and web dashboard",
                "url": "https://openclaw.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-robot",
                "logo_filename": "openclaw.svg",
                "order": 22,
                "category": "Operations",
            },
            {
                "name": "Voxhelm",
                "description": "Operator UI for local audio/video transcription and transcript exports",
                "url": "https://voxhelm.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-wave-square",
                "order": 23,
                "category": "Publishing",
            },
            {
                "name": "Graphyard",
                "description": "Metrics catalog and operator interface for the homelab metrics platform",
                "url": "https://graphyard.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-project-diagram",
                "logo_filename": "graphyard.svg",
                "order": 24,
                "category": "Operations",
            },
            {
                "name": "Grafana",
                "description": "Time-series dashboards and drill-down views for Graphyard metrics",
                "url": "https://grafana.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-area",
                "order": 25,
                "category": "Operations",
            },
            {
                "name": "OpsGate",
                "description": "Approval queue and audit surface for human-reviewed operator actions",
                "url": "https://opsgate.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-clipboard-check",
                "order": 25,
                "category": "Operations",
            },
            {
                "name": "Archive",
                "description": (
                    "Self-hosted archive for saved links, podcast episodes, and videos with summaries and public feeds"
                ),
                "url": "https://archive.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-box-archive",
                "order": 26,
                "category": "Media & Games",
            },
            # Zellij (studio), order 27, was retired on 2026-11-27; migration 0022
            # deletes its installed tile.
            # Mailgun Relay, order 28, is API-only. Migration 0023 removes its tile.
            {
                "name": "Recorder",
                "description": (
                    "Remote podcast recording — browser local-master double-ender capture "
                    "with resumable upload and per-track WAV export"
                ),
                "url": "https://recorder.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-microphone",
                "order": 29,
                "category": "Publishing",
            },
            {
                "name": "Work",
                "description": "Agent work ledger — what needs me, in progress, blocked, recently finished",
                "url": "https://work.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-tasks",
                "order": 30,
                "category": "Operations",
            },
            {
                "name": "Haushalt",
                "description": "Family finance dashboard",
                "url": "https://haushalt.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-wallet",
                "order": 31,
                "category": "Home & Documents",
            },
            {
                "name": "Opaq",
                "description": "Company cash overview",
                "url": "https://opaq.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-line",
                "order": 32,
                "category": "Home & Documents",
            },
            {
                "name": "Fallakte",
                "description": "Private legal case files",
                "url": "https://akte.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-folder-open",
                "order": 33,
                "category": "Home & Documents",
            },
            {
                "name": "Chesslab",
                "description": "Chess spaced-repetition trainer",
                "url": "https://chess.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chess-knight",
                "order": 34,
                "category": "Media & Games",
            },
            {
                "name": "Weeknotes",
                "description": "Weeknotes steering inbox and draft review",
                "url": "https://weeknotes.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-inbox",
                "order": 35,
                "category": "Publishing",
            },
            {
                "name": "Radarr",
                "description": "Movie download automation",
                "url": "https://radarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-film",
                "order": 36,
                "category": "Media & Games",
            },
            {
                "name": "Sonarr",
                "description": "TV series download automation",
                "url": "https://sonarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-tv",
                "order": 37,
                "category": "Media & Games",
            },
            {
                "name": "Prowlarr",
                "description": "Indexer management for Radarr and Sonarr",
                "url": "https://prowlarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-list",
                "order": 38,
                "category": "Media & Games",
            },
            {
                "name": "Durchreiche",
                "description": "Invite-only inquiry exchange",
                "url": "https://durchreiche.wersdoerfer.de/",
                "icon": "fas fa-exchange-alt",
                "order": 39,
                "category": "Mail & Social",
            },
            # Client project sites.
            {
                "name": "Projekt GGS Lennestraße (Staging)",
                "description": "Client project staging site for GGS Lennestraße",
                "url": "https://ggs.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 40,
                "category": "Client Projects",
            },
            {
                "name": "Projekt Villa Kunterbunt (Staging)",
                "description": "Client project staging site for Villa Kunterbunt",
                "url": "https://villakunterbunt.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 41,
                "category": "Client Projects",
            },
            {
                "name": "Projekt Django Chat (Staging)",
                "description": "Client project staging site for Django Chat",
                "url": "https://djangochat.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 42,
                "category": "Client Projects",
            },
            {
                "name": "Projekt Heis",
                "description": "Client project production site for Heis",
                "url": "https://fabian-heis.de/",
                "icon": "fas fa-flask",
                "order": 43,
                "category": "Client Projects",
            },
            {
                "name": "Projekt Marina",
                "description": "Client project production site for Marina",
                "url": "https://marina-adler.de/",
                "icon": "fas fa-flask",
                "order": 44,
                "category": "Client Projects",
            },
            {
                "name": "Projekt Verfürth (Staging)",
                "description": "Client project staging site for the Verfürth practice",
                "url": "https://verfuehrt.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 45,
                "category": "Client Projects",
            },
            {
                "name": "Gesundheit",
                "description": "Personal health dashboard (sign-in required)",
                "url": "https://gesundheit.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-heart-pulse",
                "order": 46,
                "category": "Home & Documents",
            },
            {
                "name": "Bewerbungen",
                "description": "Applications for freelance projects (sign-in required)",
                "url": "https://bewerbung.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-briefcase",
                "order": 47,
                "category": "Home & Documents",
            },
        ]

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing services or logos.")

    def preview(self, using):
        services = Service.objects.using(using)
        warnings = []
        for entry in self._default_services():
            name = entry["name"]
            try:
                service = services.get(name=name)
            except Service.DoesNotExist:
                service = Service(name=name)
                self.stdout.write(f"Would create service: {name}")
            else:
                self.stdout.write(f"Would keep service: {service.name}")
            source = packaged_logo(service, entry.get("logo_filename"), warnings)
            if source is not None:
                with source:
                    self.stdout.write(f"Would add logo for {service.name}")
        for warning in warnings:
            self.stderr.write(self.style.WARNING(warning))

    def handle(self, *args, **options):
        using = router.db_for_write(Service)
        if options["dry_run"]:
            self.preview(using)
            return
        if not transaction.get_autocommit(using=using):
            raise CommandError(f"add_default_services requires autocommit on database '{using}'.")

        # Logo files are written to storage right away, but the service rows only
        # become permanent when the transaction commits. Remember every file this
        # run stores so a failed run can take them back out again.
        stored_logo_names: list[str] = []
        messages: list[str] = []
        warnings: list[str] = []
        logo_storage = Service._meta.get_field("logo_file").storage
        committed = False

        def report_success():
            nonlocal committed
            committed = True
            for message in messages:
                self.stdout.write(self.style.SUCCESS(message))
            for warning in warnings:
                self.stderr.write(self.style.WARNING(warning))
            self.stdout.write(self.style.SUCCESS(f"\nTotal services in database: {total}"))
            # A buffered pipe can fail only when flushed.
            self.stdout.flush()
            if warnings:
                self.stderr.flush()

        try:
            with transaction.atomic(using=using):
                for entry in self._default_services():
                    service_data = entry.copy()
                    logo_filename = service_data.pop("logo_filename", None)

                    service, created = Service.objects.using(using).get_or_create(
                        name=service_data["name"], defaults=service_data
                    )

                    source = packaged_logo(service, logo_filename, warnings)
                    if source is not None:
                        with source:
                            opened = os.fstat(source.fileno())
                            # Reserve and record an exclusively owned name
                            # before copying any bytes so cleanup can remove
                            # even a partially written logo.
                            logo_field = service.logo_file.field
                            reserved_name = logo_storage.save(
                                logo_field.generate_filename(service, logo_filename),
                                ContentFile(b""),
                                max_length=logo_field.max_length,
                            )
                            stored_logo_names.append(reserved_name)
                            remaining = opened.st_size
                            with logo_storage.open(reserved_name, "wb") as destination:
                                while remaining:
                                    chunk = source.read(min(remaining, File.DEFAULT_CHUNK_SIZE))
                                    if not chunk:
                                        break
                                    write_logo_chunk(destination, chunk)
                                    remaining -= len(chunk)
                            copied = os.fstat(source.fileno())
                            if remaining or (
                                copied.st_size,
                                copied.st_mtime_ns,
                                copied.st_ctime_ns,
                            ) != (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns):
                                raise OSError(f"Packaged logo changed while copying: {logo_filename}")
                        # Storage I/O may outlive an owner edit. Reload and lock
                        # before attaching, and write only the logo and revision.
                        service = Service.objects.using(using).select_for_update().get(pk=service.pk)
                        if service.logo_file:
                            # Relinquish ownership before deletion: another
                            # upload can reuse the freed name immediately.
                            stored_logo_names.remove(reserved_name)
                            self._remove_stored_logos(logo_storage, [reserved_name], using)
                        else:
                            service.logo_file.name = reserved_name
                            service.save(using=using, update_fields=["logo_file", "updated_at"])
                            messages.append(f"Added logo for {service.name}")

                    status = "Created" if created else "Kept"
                    messages.append(f"{status} service: {service.name}")

                total = Service.objects.using(using).count()
                transaction.on_commit(report_success, using=using)
        except BaseException as error:
            if not committed:
                # An earlier on_commit callback can fail before the reporter.
                # Only compensate allocations verified unreferenced on the write DB.
                self._remove_stored_logos(logo_storage, stored_logo_names, using)
            elif isinstance(error, Exception):
                raise CommandError(
                    f"Service seed committed on database '{using}' (total services: {total}). Output failed ({error})."
                ) from error
            raise

    def _remove_stored_logos(self, storage, names: list[str], using: str) -> None:
        if not names:
            return
        try:
            # The seed list bounds the number of allocations in this lookup.
            referenced = set(
                Service.objects.using(using)
                .filter(logo_file__in=names)
                .order_by()
                .values_list("logo_file", flat=True)
                .distinct()
            )
        except Exception as error:  # noqa: BLE001 - retain allocations if ownership is unknown
            with suppress(Exception):
                self.stderr.write(self.style.WARNING(f"Could not check references for seed logo files: {error}"))
            return

        for name in names:
            if name in referenced:
                continue
            # A failed diagnostic must not interrupt cleanup or replace a seed error.
            with suppress(Exception):
                try:
                    storage.delete(name)
                except Exception as error:  # noqa: BLE001 - report the failure and keep cleaning up
                    self.stderr.write(self.style.WARNING(f"Could not remove logo file {name}: {error}"))
                else:
                    self.stderr.write(f"Removed logo file {name} (unused allocation)")
