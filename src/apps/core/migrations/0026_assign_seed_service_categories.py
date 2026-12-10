"""Put seeded dashboard tiles into their dashboard groups.

Only tiles whose URL is exactly a current or historical seed URL are assigned;
every other tile stays uncategorized ("Other"). Seeds without a URL are matched
by their exact seed name and an empty URL instead. Tiles that already have a
category keep it. The reverse is a no-op; reversing 0025 drops the column.
"""

from django.db import migrations
from django.db.models import Q
from django.utils import timezone

HOME = "Home & Documents"
OPERATIONS = "Operations"
MAIL_SOCIAL = "Mail & Social"
MEDIA = "Media & Games"
PUBLISHING = "Publishing"
CLIENT_PROJECTS = "Client Projects"

SEED_URL_CATEGORIES = {
    "https://homeassistant.home.xn--wersdrfer-47a.de/": HOME,
    "https://paperless.home.xn--wersdrfer-47a.de/": HOME,
    "https://vault.home.xn--wersdrfer-47a.de/": HOME,
    "https://haushalt.home.xn--wersdrfer-47a.de/": HOME,
    "https://opaq.home.xn--wersdrfer-47a.de/": HOME,
    "https://akte.home.xn--wersdrfer-47a.de/": HOME,
    "https://nyxmon.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://unifi.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://deploy.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://asrock.fritz.box/": OPERATIONS,
    "https://echoport.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://openclaw.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://graphyard.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://grafana.home.xn--wersdrfer-47a.de/": OPERATIONS,
    # Seeded by migration 0014; the current seed list no longer has this tile.
    "https://grafana.home.xn--wersdrfer-47a.de/d/logyard-home/logyard-overview": OPERATIONS,
    "https://opsgate.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://work.home.xn--wersdrfer-47a.de/": OPERATIONS,
    "https://webmail.home.xn--wersdrfer-47a.de/": MAIL_SOCIAL,
    "https://mailadmin.home.xn--wersdrfer-47a.de/": MAIL_SOCIAL,
    # Migration 0023 accepted both spellings of the Fediverse URL.
    "https://fedi.python-podcast.de/": MAIL_SOCIAL,
    "https://fedi.python-podcast.de": MAIL_SOCIAL,
    "https://fedi.wersdoerfer.de/": MAIL_SOCIAL,
    "https://durchreiche.wersdoerfer.de/": MAIL_SOCIAL,
    "https://music.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://media.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://metube.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://torrent.home.wersdörfer.de": MEDIA,
    # The URL migration 0007 wrote before commit 69ed3fc corrected it in place.
    "https://torrent.wersdörfer.de": MEDIA,
    "https://radarr.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://sonarr.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://prowlarr.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://chess.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://archive.home.xn--wersdrfer-47a.de/": MEDIA,
    "https://wersdoerfer.de/cms": PUBLISHING,
    "https://python-podcast.de/cms": PUBLISHING,
    "https://voxhelm.home.xn--wersdrfer-47a.de/": PUBLISHING,
    "https://recorder.home.xn--wersdrfer-47a.de/": PUBLISHING,
    "https://weeknotes.home.xn--wersdrfer-47a.de/": PUBLISHING,
    "https://ggs.staging.django-cast.com/": CLIENT_PROJECTS,
    "https://villakunterbunt.staging.django-cast.com/": CLIENT_PROJECTS,
    "https://djangochat.staging.django-cast.com/": CLIENT_PROJECTS,
    "https://fabian-heis.de/": CLIENT_PROJECTS,
    "https://marina-adler.de/": CLIENT_PROJECTS,
    "https://verfuehrt.staging.django-cast.com/": CLIENT_PROJECTS,
    # Staging URLs that migration 0024 leaves alone when the production tile exists.
    "https://heis.staging.django-cast.com/": CLIENT_PROJECTS,
    "https://heis.staging.django-cast.com": CLIENT_PROJECTS,
    "https://marina.staging.django-cast.com/": CLIENT_PROJECTS,
    "https://marina.staging.django-cast.com": CLIENT_PROJECTS,
}

# Seeds without a URL cannot be told apart by URL.
URLLESS_SEED_CATEGORIES = {
    "RustFS": OPERATIONS,
    "Minecraft": MEDIA,
}


def seed_category(url, name):
    # Plain dict lookups compare exactly, whatever the database collation.
    if url:
        return SEED_URL_CATEGORIES.get(url)
    return URLLESS_SEED_CATEGORIES.get(name)


def assign_seed_service_categories(apps, schema_editor):
    Service = apps.get_model("core", "Service")
    services = Service.objects.using(schema_editor.connection.alias)
    candidates = services.filter(
        Q(url__in=SEED_URL_CATEGORIES) | Q(url="", name__in=URLLESS_SEED_CATEGORIES), category=""
    )
    for pk, url, name in candidates.values_list("pk", "url", "name"):
        category = seed_category(url, name)
        if category:
            # Only while the row still has the URL and name that were checked.
            # A Python datetime, not the database's Now(): SQLite's Now() keeps
            # only milliseconds, which the admin's revision check never matches.
            services.filter(pk=pk, category="", url=url, name=name).update(
                category=category, updated_at=timezone.now()
            )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0025_service_category"),
    ]

    operations = [
        migrations.RunPython(assign_seed_service_categories, migrations.RunPython.noop),
    ]
