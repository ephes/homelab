"""Regroup the seeded dashboard tiles by use and shorten their descriptions.

The groups before followed the kind of software. The new ones put what is
opened daily first and the server tools last. A tile moves only while it still
has its seed URL and its seeded group, and its description changes only while it
is the seeded text, so tiles the owner regrouped or described keep that. Tiles
without a URL are matched by their name. A moved tile gets the order of its new
place, because the first tile of a group decides where the group appears. The
reverse is a no-op.
"""

from django.db import migrations
from django.utils import timezone

DAILY = "Alltag"
WORK = "Arbeit"
PUBLISHING = "Veröffentlichen"
MEDIA = "Medien & Spiele"
TECHNOLOGY = "Technik"

# Seed name, seed URL, seeded group, new group, new order, seeded description, new description.
TILES = [
    (
        "Work",
        "https://work.home.xn--wersdrfer-47a.de/",
        "Operations",
        DAILY,
        10,
        "Agent work ledger — what needs me, in progress, blocked, recently finished",
        "Aufgaben und laufende Arbeit",
    ),
    (
        "Haushalt",
        "https://haushalt.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        11,
        "Family finance dashboard",
        "Ausgaben und Budget der Familie",
    ),
    (
        "Home Assistant",
        "https://homeassistant.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        12,
        "Smart home automation platform for controlling lights, sensors, and devices",
        "Licht, Sensoren und Geräte",
    ),
    (
        "Paperless-ngx",
        "https://paperless.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        13,
        "Document management system for transforming paper into searchable digital archives",
        "Eingescannte Dokumente",
    ),
    (
        "Vaultwarden",
        "https://vault.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        14,
        "Self-hosted password manager compatible with Bitwarden clients",
        "Passwörter",
    ),
    (
        "SnappyMail",
        "https://webmail.home.xn--wersdrfer-47a.de/",
        "Mail & Social",
        DAILY,
        15,
        "Self-hosted webmail client for IMAP/SMTP access",
        "E-Mails lesen und schreiben",
    ),
    (
        "Gesundheit",
        "https://gesundheit.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        16,
        "Personal health dashboard (sign-in required)",
        "Eigene Gesundheitsdaten",
    ),
    (
        "Fallakte",
        "https://akte.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        DAILY,
        17,
        "Private legal case files",
        "Private Rechtsfälle",
    ),
    (
        "Archive",
        "https://archive.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        DAILY,
        18,
        "Self-hosted archive for saved links, podcast episodes, and videos with summaries and public feeds",
        "Gespeicherte Links, Folgen und Videos",
    ),
    (
        "Chesslab",
        "https://chess.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        DAILY,
        19,
        "Chess spaced-repetition trainer",
        "Schach üben",
    ),
    (
        "Opaq",
        "https://opaq.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        WORK,
        30,
        "Company cash overview",
        "Geldübersicht der Firma",
    ),
    (
        "Bewerbungen",
        "https://bewerbung.home.xn--wersdrfer-47a.de/",
        "Home & Documents",
        WORK,
        31,
        "Applications for freelance projects (sign-in required)",
        "Freiberufliche Projekte",
    ),
    (
        "Durchreiche",
        "https://durchreiche.wersdoerfer.de/",
        "Mail & Social",
        WORK,
        32,
        "Invite-only inquiry exchange",
        "Anfragen, nur mit Einladung",
    ),
    (
        "Projekt GGS Lennestraße (Staging)",
        "https://ggs.staging.django-cast.com/",
        "Client Projects",
        WORK,
        33,
        "Client project staging site for GGS Lennestraße",
        "Kundenprojekt, Testseite",
    ),
    (
        "Projekt Villa Kunterbunt (Staging)",
        "https://villakunterbunt.staging.django-cast.com/",
        "Client Projects",
        WORK,
        34,
        "Client project staging site for Villa Kunterbunt",
        "Kundenprojekt, Testseite",
    ),
    (
        "Projekt Django Chat (Staging)",
        "https://djangochat.staging.django-cast.com/",
        "Client Projects",
        WORK,
        35,
        "Client project staging site for Django Chat",
        "Kundenprojekt, Testseite",
    ),
    (
        "Projekt Heis",
        "https://fabian-heis.de/",
        "Client Projects",
        WORK,
        36,
        "Client project production site for Heis",
        "Kundenprojekt, live",
    ),
    (
        "Projekt Marina",
        "https://marina-adler.de/",
        "Client Projects",
        WORK,
        37,
        "Client project production site for Marina",
        "Kundenprojekt, live",
    ),
    (
        "Projekt Verfürth (Staging)",
        "https://verfuehrt.staging.django-cast.com/",
        "Client Projects",
        WORK,
        38,
        "Client project staging site for the Verfürth practice",
        "Kundenprojekt, Testseite",
    ),
    (
        "Python Podcast CMS",
        "https://python-podcast.de/cms",
        "Publishing",
        PUBLISHING,
        50,
        "Wagtail admin for python-podcast.de",
        "Podcast-Seite bearbeiten",
    ),
    (
        "Family Blog CMS",
        "https://wersdoerfer.de/cms",
        "Publishing",
        PUBLISHING,
        51,
        "Wagtail admin for the family blog",
        "Familienblog bearbeiten",
    ),
    (
        "Weeknotes",
        "https://weeknotes.home.xn--wersdrfer-47a.de/",
        "Publishing",
        PUBLISHING,
        52,
        "Weeknotes steering inbox and draft review",
        "Wochennotizen prüfen",
    ),
    (
        "Recorder",
        "https://recorder.home.xn--wersdrfer-47a.de/",
        "Publishing",
        PUBLISHING,
        53,
        "Remote podcast recording — browser local-master double-ender capture with resumable upload and per-track WAV export",
        "Podcast aus der Ferne aufnehmen",
    ),
    (
        "Voxhelm",
        "https://voxhelm.home.xn--wersdrfer-47a.de/",
        "Publishing",
        PUBLISHING,
        54,
        "Operator UI for local audio/video transcription and transcript exports",
        "Audio und Video verschriftlichen",
    ),
    (
        "Mastodon",
        "https://fedi.wersdoerfer.de/",
        "Mail & Social",
        PUBLISHING,
        55,
        "Mastodon instance for wersdoerfer.de",
        "Fediverse für wersdoerfer.de",
    ),
    (
        "GoToSocial",
        "https://fedi.python-podcast.de/",
        "Mail & Social",
        PUBLISHING,
        56,
        "Fediverse server (GoToSocial) for python-podcast.de",
        "Fediverse für python-podcast.de",
    ),
    (
        "Navidrome",
        "https://music.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        70,
        "Self-hosted music streaming server (Subsonic-compatible)",
        "Musik",
    ),
    (
        "Jellyfin",
        "https://media.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        71,
        "Self-hosted video server for movies, TV, and downloads",
        "Filme und Serien",
    ),
    (
        "Minecraft",
        "",
        "Media & Games",
        MEDIA,
        72,
        "Java Edition server - Connect at macmini.fritz.box:25565",
        "Server: macmini.fritz.box:25565",
    ),
    (
        "MeTube",
        "https://metube.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        73,
        "Share-sheet video downloader to Jellyfin (yt-dlp queue)",
        "Videos herunterladen",
    ),
    (
        "qBittorrent",
        "https://torrent.home.wersdörfer.de",
        "Media & Games",
        MEDIA,
        74,
        "BitTorrent client for downloads and seeding",
        "Torrents herunterladen",
    ),
    (
        "Radarr",
        "https://radarr.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        75,
        "Movie download automation",
        "Filme besorgen",
    ),
    (
        "Sonarr",
        "https://sonarr.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        76,
        "TV series download automation",
        "Serien besorgen",
    ),
    (
        "Prowlarr",
        "https://prowlarr.home.xn--wersdrfer-47a.de/",
        "Media & Games",
        MEDIA,
        77,
        "Indexer management for Radarr and Sonarr",
        "Quellen für Radarr und Sonarr",
    ),
    (
        "Nyxmon",
        "https://nyxmon.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        90,
        "System monitoring and metrics dashboard for homelab infrastructure",
        "Überwachung der Dienste",
    ),
    (
        "Grafana",
        "https://grafana.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        91,
        "Time-series dashboards and drill-down views for Graphyard metrics",
        "Messwerte als Diagramme",
    ),
    (
        "Logyard",
        "https://grafana.home.xn--wersdrfer-47a.de/d/logyard-home/logyard-overview",
        "Operations",
        TECHNOLOGY,
        92,
        "Central homelab logs in the shared Grafana Explore and Logyard dashboard flow",
        "Protokolle aller Rechner",
    ),
    (
        "Graphyard",
        "https://graphyard.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        93,
        "Metrics catalog and operator interface for the homelab metrics platform",
        "Katalog der Messwerte",
    ),
    (
        "FastDeploy",
        "https://deploy.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        94,
        "Deployment automation platform for managing web applications via API and web interface",
        "Dienste ausliefern",
    ),
    (
        "Echoport",
        "https://echoport.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        95,
        "Backup orchestration service for SQLite databases and config files",
        "Sicherungen",
    ),
    (
        "RustFS",
        "",
        "Operations",
        TECHNOLOGY,
        96,
        "S3-compatible object storage (RustFS on Fractal) for backups and application data. S3 API at https://s3.home.xn--wersdrfer-47a.de/ (LAN and Tailnet, signed requests only, no web console)",
        "S3-Speicher, ohne Webseite",
    ),
    (
        "OpenClaw",
        "https://openclaw.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        97,
        "AI automation gateway and web dashboard",
        "KI-Automatisierung",
    ),
    (
        "Unifi",
        "https://unifi.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        98,
        "Self-hosted network controller for managing WiFi access points and switches",
        "WLAN und Netzwerk",
    ),
    (
        "PostfixAdmin",
        "https://mailadmin.home.xn--wersdrfer-47a.de/",
        "Mail & Social",
        TECHNOLOGY,
        99,
        "Mail user and alias management for self-hosted email",
        "Postfächer und Aliase",
    ),
    (
        "Fractal IPMI",
        "https://asrock.fritz.box/",
        "Operations",
        TECHNOLOGY,
        100,
        "IPMI/BMC management interface for the fractal server",
        "Fernwartung, zurzeit ohne Netz",
    ),
    (
        "OpsGate",
        "https://opsgate.home.xn--wersdrfer-47a.de/",
        "Operations",
        TECHNOLOGY,
        101,
        "Approval queue and audit surface for human-reviewed operator actions",
        "Freigaben für Eingriffe",
    ),
]

# Other spellings of seed URLs that earlier migrations accepted.
URL_ALIASES = {
    "https://fedi.python-podcast.de": "https://fedi.python-podcast.de/",
    "https://torrent.wersdörfer.de": "https://torrent.home.wersdörfer.de",
}

BY_URL = {url: tile for tile in TILES if (url := tile[1])}
BY_NAME = {tile[0]: tile for tile in TILES if not tile[1]}


def seeded_tile(url, name):
    # Plain dict lookups compare exactly, whatever the database collation.
    return BY_URL.get(URL_ALIASES.get(url, url)) if url else BY_NAME.get(name)


def regroup_tiles(apps, schema_editor):
    services = apps.get_model("core", "Service").objects.using(schema_editor.connection.alias)
    for pk, name, url, category, description in services.values_list("pk", "name", "url", "category", "description"):
        tile = seeded_tile(url, name)
        if tile is None or category != tile[2]:
            continue
        changes = {"category": tile[3], "order": tile[4]}
        if description == tile[5]:
            changes["description"] = tile[6]
        # A Python datetime, not Now(): see 0026.
        services.filter(pk=pk, name=name, url=url, category=category, description=description).update(
            **changes, updated_at=timezone.now()
        )


class Migration(migrations.Migration):
    dependencies = [("core", "0028_add_bewerbungen_service")]
    operations = [migrations.RunPython(regroup_tiles, migrations.RunPython.noop)]
