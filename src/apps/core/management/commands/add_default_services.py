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
            # Alltag
            {
                "name": "Work",
                "description": "Aufgaben und laufende Arbeit",
                "url": "https://work.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-tasks",
                "order": 10,
                "category": "Alltag",
            },
            {
                "name": "Haushalt",
                "description": "Ausgaben und Budget der Familie",
                "url": "https://haushalt.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-wallet",
                "order": 11,
                "category": "Alltag",
            },
            {
                "name": "Home Assistant",
                "description": "Licht, Sensoren und Geräte",
                "url": "https://homeassistant.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-home",
                "logo_filename": "home-assistant.png",
                "order": 12,
                "category": "Alltag",
            },
            {
                "name": "Paperless-ngx",
                "description": "Eingescannte Dokumente",
                "url": "https://paperless.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-file-alt",
                "logo_filename": "paperless.png",
                "order": 13,
                "category": "Alltag",
            },
            {
                "name": "Vaultwarden",
                "description": "Passwörter",
                "url": "https://vault.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-lock",
                "logo_filename": "vaultwarden.svg",
                "order": 14,
                "category": "Alltag",
            },
            {
                "name": "SnappyMail",
                "description": "E-Mails lesen und schreiben",
                "url": "https://webmail.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-envelope",
                "logo_filename": "snappymail.svg",
                "order": 15,
                "category": "Alltag",
            },
            {
                "name": "Gesundheit",
                "description": "Eigene Gesundheitsdaten",
                "url": "https://gesundheit.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-heart-pulse",
                "order": 16,
                "category": "Alltag",
            },
            {
                "name": "Fallakte",
                "description": "Private Rechtsfälle",
                "url": "https://akte.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-folder-open",
                "order": 17,
                "category": "Alltag",
            },
            {
                "name": "Archive",
                "description": "Gespeicherte Links, Folgen und Videos",
                "url": "https://archive.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-box-archive",
                "order": 18,
                "category": "Alltag",
            },
            {
                "name": "Chesslab",
                "description": "Schach üben",
                "url": "https://chess.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chess-knight",
                "order": 19,
                "category": "Alltag",
            },
            {
                "name": "Plausch",
                "description": "Chat mit Themen, nur mit Einladung",
                "url": "https://plausch.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-comments",
                "logo_filename": "plausch.svg",
                "order": 20,
                "category": "Alltag",
            },
            # Arbeit
            {
                "name": "Opaq",
                "description": "Geldübersicht der Firma",
                "url": "https://opaq.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-line",
                "order": 30,
                "category": "Arbeit",
            },
            {
                "name": "Bewerbungen",
                "description": "Freiberufliche Projekte",
                "url": "https://bewerbung.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-briefcase",
                "order": 31,
                "category": "Arbeit",
            },
            {
                "name": "Durchreiche",
                "description": "Anfragen, nur mit Einladung",
                "url": "https://durchreiche.wersdoerfer.de/",
                "icon": "fas fa-exchange-alt",
                "order": 32,
                "category": "Arbeit",
            },
            {
                "name": "Projekt GGS Lennestraße (Staging)",
                "description": "Kundenprojekt, Testseite",
                "url": "https://ggs.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 33,
                "category": "Arbeit",
            },
            {
                "name": "Projekt Villa Kunterbunt (Staging)",
                "description": "Kundenprojekt, Testseite",
                "url": "https://villakunterbunt.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 34,
                "category": "Arbeit",
            },
            {
                "name": "Projekt Django Chat (Staging)",
                "description": "Kundenprojekt, Testseite",
                "url": "https://djangochat.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 35,
                "category": "Arbeit",
            },
            {
                "name": "Projekt Heis",
                "description": "Kundenprojekt, live",
                "url": "https://fabian-heis.de/",
                "icon": "fas fa-flask",
                "order": 36,
                "category": "Arbeit",
            },
            {
                "name": "Projekt Marina",
                "description": "Kundenprojekt, live",
                "url": "https://marina-adler.de/",
                "icon": "fas fa-flask",
                "order": 37,
                "category": "Arbeit",
            },
            {
                "name": "Projekt Verfürth (Staging)",
                "description": "Kundenprojekt, Testseite",
                "url": "https://verfuehrt.staging.django-cast.com/",
                "icon": "fas fa-flask",
                "order": 38,
                "category": "Arbeit",
            },
            # Veröffentlichen
            {
                "name": "Python Podcast CMS",
                "description": "Podcast-Seite bearbeiten",
                "url": "https://python-podcast.de/cms",
                "icon": "fas fa-podcast",
                "logo_filename": "wagtail.svg",
                "order": 50,
                "category": "Veröffentlichen",
            },
            {
                "name": "Family Blog CMS",
                "description": "Familienblog bearbeiten",
                "url": "https://wersdoerfer.de/cms",
                "icon": "fas fa-feather-alt",
                "logo_filename": "wagtail.svg",
                "order": 51,
                "category": "Veröffentlichen",
            },
            {
                "name": "Weeknotes",
                "description": "Wochennotizen prüfen",
                "url": "https://weeknotes.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-inbox",
                "order": 52,
                "category": "Veröffentlichen",
            },
            {
                "name": "Recorder",
                "description": "Podcast aus der Ferne aufnehmen",
                "url": "https://recorder.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-microphone",
                "order": 53,
                "category": "Veröffentlichen",
            },
            {
                "name": "Voxhelm",
                "description": "Audio und Video verschriftlichen",
                "url": "https://voxhelm.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-wave-square",
                "order": 54,
                "category": "Veröffentlichen",
            },
            {
                "name": "Mastodon",
                "description": "Fediverse für wersdoerfer.de",
                "url": "https://fedi.wersdoerfer.de/",
                "icon": "fab fa-mastodon",
                "order": 55,
                "category": "Veröffentlichen",
            },
            {
                "name": "GoToSocial",
                "description": "Fediverse für python-podcast.de",
                "url": "https://fedi.python-podcast.de/",
                "icon": "fas fa-comment-dots",
                "order": 56,
                "category": "Veröffentlichen",
            },
            # Medien & Spiele
            {
                "name": "Navidrome",
                "description": "Musik",
                "url": "https://music.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-music",
                "logo_filename": "navidrome.png",
                "order": 70,
                "category": "Medien & Spiele",
            },
            {
                "name": "Jellyfin",
                "description": "Filme und Serien",
                "url": "https://media.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-film",
                "logo_filename": "jellyfin.svg",
                "order": 71,
                "category": "Medien & Spiele",
            },
            {
                "name": "Minecraft",
                "description": "Server: macmini.fritz.box:25565",
                "url": "",
                "icon": "fas fa-cube",
                "logo_filename": "minecraft.png",
                "order": 72,
                "category": "Medien & Spiele",
            },
            {
                "name": "MeTube",
                "description": "Videos herunterladen",
                "url": "https://metube.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-cloud-download-alt",
                "order": 73,
                "category": "Medien & Spiele",
            },
            {
                "name": "qBittorrent",
                "description": "Torrents herunterladen",
                "url": "https://torrent.home.wersdörfer.de",
                "icon": "fas fa-magnet",
                "logo_filename": "qbittorrent.svg",
                "order": 74,
                "category": "Medien & Spiele",
            },
            {
                "name": "Radarr",
                "description": "Filme besorgen",
                "url": "https://radarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-film",
                "order": 75,
                "category": "Medien & Spiele",
            },
            {
                "name": "Sonarr",
                "description": "Serien besorgen",
                "url": "https://sonarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-tv",
                "order": 76,
                "category": "Medien & Spiele",
            },
            {
                "name": "Prowlarr",
                "description": "Quellen für Radarr und Sonarr",
                "url": "https://prowlarr.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-list",
                "order": 77,
                "category": "Medien & Spiele",
            },
            # Technik
            {
                "name": "Nyxmon",
                "description": "Überwachung der Dienste",
                "url": "https://nyxmon.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-line",
                "logo_filename": "nyxmon.png",
                "order": 90,
                "category": "Technik",
            },
            {
                "name": "Grafana",
                "description": "Messwerte als Diagramme",
                "url": "https://grafana.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-chart-area",
                "order": 91,
                "category": "Technik",
            },
            {
                "name": "Graphyard",
                "description": "Katalog der Messwerte",
                "url": "https://graphyard.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-project-diagram",
                "logo_filename": "graphyard.svg",
                "order": 93,
                "category": "Technik",
            },
            {
                "name": "FastDeploy",
                "description": "Dienste ausliefern",
                "url": "https://deploy.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-rocket",
                "order": 94,
                "category": "Technik",
            },
            {
                "name": "Echoport",
                "description": "Sicherungen",
                "url": "https://echoport.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-cloud-upload-alt",
                "logo_filename": "echoport.svg",
                "order": 95,
                "category": "Technik",
            },
            {
                # MinIO was retired on 2026-11-17; migration 0018 turns its tile
                # into this one. RustFS has no web console, so there is no link.
                "name": "RustFS",
                "description": "S3-Speicher, ohne Webseite",
                "url": "",
                "icon": "fas fa-database",
                "logo_filename": "rustfs.png",
                "order": 96,
                "category": "Technik",
            },
            {
                "name": "OpenClaw",
                "description": "KI-Automatisierung",
                "url": "https://openclaw.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-robot",
                "logo_filename": "openclaw.svg",
                "order": 97,
                "category": "Technik",
            },
            {
                "name": "Unifi",
                "description": "WLAN und Netzwerk",
                "url": "https://unifi.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-network-wired",
                "logo_filename": "unifi.png",
                "order": 98,
                "category": "Technik",
            },
            {
                "name": "PostfixAdmin",
                "description": "Postfächer und Aliase",
                "url": "https://mailadmin.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-users-cog",
                "logo_filename": "postfixadmin.svg",
                "order": 99,
                "category": "Technik",
            },
            {
                "name": "Fractal IPMI",
                "description": "Fernwartung, zurzeit ohne Netz",
                "url": "https://asrock.fritz.box/",
                "icon": "fas fa-microchip",
                "logo_filename": "fractal-ipmi.svg",
                "is_active": True,
                "order": 100,
                "category": "Technik",
            },
            {
                "name": "OpsGate",
                "description": "Freigaben für Eingriffe",
                "url": "https://opsgate.home.xn--wersdrfer-47a.de/",
                "icon": "fas fa-clipboard-check",
                "order": 101,
                "category": "Technik",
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
