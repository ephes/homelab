# Services Management

This guide covers managing services in Homelab - the core feature of the application.

## Understanding Services

Services in Homelab represent any web-based application or tool you run on your home network. Each service has:

- **Name**: Display name
- **Description**: Brief explanation
- **URL**: Direct link to the service
- **Logo**: Custom logo file (PNG, JPG, SVG)
- **Icon**: Font Awesome icon (fallback if no logo)
- **Category**: Dashboard group heading
- **Status**: Active or inactive
- **Order**: Display position

## Minecraft power switch

The **Minecraft** tile shows the local Java Edition server's status and lets you
start or stop it. The tile shows **Läuft** once systemd reports the unit active and
the game port accepts a TCP connection. If systemd reports the unit active while
the game port is still closed, the tile shows **Startet…** and enables **Stoppen**
so you can stop a hung server. The button is disabled while systemd activates or
deactivates the unit. The tile refreshes every 2.5 seconds during startup and
shutdown and every 30 seconds in stable states. If systemd confirms the unit
is active but the TCP probe cannot confirm readiness (any probe failure other
than a refused connection, such as a timeout), the tile shows **Unbekannt**,
keeps **Stoppen** available and retries after 2.5 seconds. **Stoppen** asks for
confirmation because stopping the server disconnects all players.

If systemd reports a failed unit, the tile shows **Minecraft-Dienst fehlgeschlagen**.
Select **Starten** to try again. Polling only checks the status. After a normal
stop the tile shows **Aus**.

A failed status request, a response that takes more than 10 seconds, or a
response without a recognized state and a boolean `active` flag shows
**Unbekannt**, disables the power button and retries after 30 seconds.
The tile waits up to 10 seconds for a start or stop confirmation, including
the response body. If confirmation is unavailable, the tile reports it and
checks the current server status after 2.5 seconds without resending the command.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `MINECRAFT_CONTROL_UNIT` | `minecraft-java.service` in production, empty in base, local and test | Local systemd `.service` unit. An empty value hides the switch and disables its endpoint. |
| `MINECRAFT_PORT_HOST` | `127.0.0.1` | Host for the TCP readiness check. |
| `MINECRAFT_PORT` | `25565` | TCP port for the readiness check. |

Production needs the ops-managed polkit rule granting the `homelab` system user
permission to start and stop `minecraft-java.service` over the system D-Bus.
If you configure a different unit, its start and stop permissions must match the
configured name. Reading the unit status requires no special privileges.

The power endpoint follows the dashboard's Traefik access rules. Clients on the
LAN or Tailnet can use it directly, and external clients use the dashboard's
shared Basic Auth credentials. Dashboard actions require a Django CSRF token.
[Traefik authentication](traefik-auth.md)

The endpoint returns HTTP 404 for every request method when the control unit is
unset. When enabled, its GET response includes `state` and `active`. The `active`
flag indicates that systemd confirmed the unit is active, independently of the
TCP readiness check.

The tile script's test (`tests/core/test_minecraft_ui.cjs`) runs through `node --test`
when Node.js 18 or newer is on `PATH`; otherwise pytest skips it.

## Service Model

### Database Schema

```python
class Service(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    url = models.URLField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    logo_file = models.FileField(upload_to="services/logos/", blank=True)
    category = models.CharField(max_length=50, blank=True, default="", db_default="")
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

### Field Details

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | String | Yes | Unique service identifier |
| description | Text | No | Detailed service information |
| url | URL | No | Full URL including protocol |
| logo_file | File | No | Custom logo image (PNG, JPG, SVG) |
| icon | String | No | Font Awesome icon class (fallback) |
| category | String | No | Dashboard group heading (up to 50 characters, empty: "Sonstiges") |
| is_active | Boolean | Yes | Show/hide on dashboard |
| order | Integer | Yes | Sort position (default: 0) |

## Historical service seeds

Service seed migrations insert missing named services in the database selected
by the migration connection. Existing rows keep their owner-managed fields,
including URLs, status, ordering and logo references. Reversing a seed migration
retains both existing and newly seeded services: the original migrations did not
record which rows they created, so deletion cannot safely infer ownership.
Remove unwanted services explicitly through the admin interface.

This policy applies when these historical migrations are executed in the future;
editing them neither reruns already-applied migrations nor restores rows or values
changed by an older execution. The historical `0011_update_open_webui_service`
remains an intentional URL/icon/status update, now scoped to its migration
connection, with its existing no-op reverse. No new schema migration is needed.

## Managing via Admin Interface

### Adding Services

1. Navigate to `/admin/`
2. Click "Services" → "Add Service"
3. Fill in required fields
4. Save

### Bulk Import

On the source installation, export the services to a fixture.

```bash
just manage dumpdata --natural-primary core.service --indent 2 > services.json
```

Transfer the fixture to the destination and import it there. Django updates services
with matching names and creates any missing services. Fixtures exported without
`--natural-primary` (older backups) still load, but they match services by numeric ID
and can overwrite an unrelated service with the same ID on another installation;
re-export them with `--natural-primary` before transferring them.

Copy uploaded logos separately into `MEDIA_ROOT/services/logos/` without overwriting
existing files, for example with `rsync --ignore-existing`. If the destination already
has a different file at the same path, copy the incoming logo under a new name and
change that service's `logo_file` value in the fixture before loading it.

```bash
just manage loaddata services.json
```

## Service Organization

### Dashboard Groups

The dashboard groups tiles under a heading per **Category**. Tiles with the same
category text form one group (the match is exact, so `Media` and `media` are two
groups). A group appears at the position of its first tile by `order` (then
name), and tiles keep their `order` within the group. Tiles without a category
(or only whitespace) are listed under **Sonstiges**, which always comes last; a
category literally named `Sonstiges` joins that group.

The built-in services use these groups, sorted by how often they are opened:
Alltag (daily), Arbeit (company and client projects), Veröffentlichen
(publishing), Medien & Spiele and Technik (server tools). The names are a
matter of taste. Tiles are small, so keep a description to a few words. To rename a group or move a tile, change the category in the
admin, either on the service page or inline in the service list; renaming a
group means changing each of its tiles. The list can be filtered by category.

The dashboard filter hides a group's heading together with its section while
none of its tiles match.

### Naming Conventions

- Use clear, recognizable names
- Include version if relevant: "PostgreSQL 15"
- Avoid abbreviations unless well-known
- Be consistent with capitalization

## Logo and Icon Management

### Service Logos

Homelab supports custom logo files for services, providing a more polished appearance:

**Supported Formats**:
- PNG (recommended for raster images)
- JPG/JPEG (for photos)
- SVG (recommended for vector graphics)

**Logo Guidelines**:
- Recommended size: 80x80 pixels (will be resized automatically)
- Transparent backgrounds work best
- Square aspect ratio preferred
- Keep file sizes under 500KB

**Adding Logos via Admin**:
1. Navigate to service in admin
2. Click "Choose File" in Logo file field
3. Select image from your computer
4. Save the service

**Default Service Logos**:
Several built-in services, including Home Assistant, Nyxmon, and Graphyard, come with pre-configured
logos, while others such as FastDeploy, Grafana, Archive, OpsGate, and Work (the agent work ledger at
`https://work.home.xn--wersdrfer-47a.de/`) use a curated icon fallback. They are
automatically added when you run:
```bash
just manage add_default_services
```
In production the ops-control homelab deploy runs this command, so a new default tile appears
after the next `just deploy-one homelab`.

The command creates missing defaults by name and preserves all fields on existing
services, including owner URLs, descriptions, icons, display order and active status.
It still fills a missing built-in logo without replacing an existing logo. To reset
a service, edit it explicitly in the admin. When a service needs a logo and the
packaged image is missing or is a nonregular file (such as a directory or FIFO),
the command skips logo storage, warns on stderr after commit and the tile uses
its icon fallback.

Run the command with autocommit enabled on the Service write database. An
existing transaction on that database is rejected before any rows or logos are
written, so the command can clean up its logo allocations if the seed fails.

The command reports created and kept services, added logos, and the total only
after the database commits. It counts services inside the seed transaction, so
later writes leave the reported total unchanged. If counting fails, the seed
rolls back before publishing success messages. Cleanup diagnostics for a failed
run go to stderr.
If stderr fails during cleanup, the command continues cleaning up eligible logo
allocations and preserves the original seed error.
If writing or flushing the report fails after commit, the command raises a
`CommandError` with the write database alias and committed service total. The
services and logos stay in place, and the CLI exits with an error status.

OpsGate was retired on 2026-11-10 (stopped, data kept): its production tile is set
inactive (`is_active=false`) and, because the command keeps the active status of an
existing service, stays hidden across deploys. The seed entry is unchanged, so only a
fresh installation would create it (active).
MinIO was retired on 2026-11-17; RustFS on Fractal is the only S3 store. The seed
entry `MinIO` is replaced by `RustFS` (logo `rustfs.png`, icon `fas fa-database`,
no link: RustFS runs without a web console; the S3 API is
`https://s3.home.xn--wersdrfer-47a.de/`, LAN and Tailnet only). Migration
`0018_replace_minio_with_rustfs` turns an installed MinIO tile into the RustFS tile,
narrowly guarded: only a tile named `MinIO` that still links to the retired console
`https://minio.home.xn--wersdrfer-47a.de/` changes. Its name and URL are replaced, its
description and icon only while they are the old seed values, and its logo reference is
cleared only while it names a seeded `minio*.png` copy, so the next
`add_default_services` run fills the RustFS logo. Active status and order stay. If a
`RustFS` tile already exists, the MinIO tile is only set inactive. The stored MinIO logo
file stays in `MEDIA_ROOT/services/logos/` (unreferenced), and the reverse migration
keeps the replacement.
Zellij web was retired on 2026-11-27 (the owner uses herdr, T3 Code and Claude
Desktop instead, and ops-control removed the route). The seed entry `Zellij (studio)`
is gone, and migration `0022_remove_retired_zellij_tile` deletes every installed tile
that still links to `https://zellij.home.xn--wersdrfer-47a.de/`, whatever its name;
other tiles stay. The reverse migration does not bring the tile back.

Open WebUI was retired, and Mailgun Relay has an API with no dashboard. Migration
`0023_refresh_service_tiles` deletes tiles whose URLs exactly match
`https://open-webui.home.xn--wersdrfer-47a.de/` or `https://mailgun.home.xn--wersdrfer-47a.de/`,
regardless of their names. After those deletions, it renames `Takahe` to
`GoToSocial` if the name is available and the tile links to
`https://fedi.python-podcast.de` with or without a trailing slash. The description
changes only if it still matches the original seed text, `Fediverse server for
python-podcast.de`. The tile keeps its stored URL, icon, logo, active status and
order. Reversing the migration keeps these changes. A fresh installation shows
`GoToSocial` active at order 18.

The deploy seed command adds missing tiles for Haushalt, Opaq, Fallakte, Chesslab,
Weeknotes, Radarr, Sonarr, Prowlarr and Durchreiche at orders 31–39. The staging
tiles for Projekt GGS Lennestraße, Projekt Villa Kunterbunt and Projekt Django Chat
follow at orders 40–42. Projekt Heis and Projekt Marina link to
`https://fabian-heis.de/` and `https://marina-adler.de/` at orders 43 and 44.
Projekt Verfürth (Staging) links to `https://verfuehrt.staging.django-cast.com/`
at order 45 (the practice website's staging deployment; its production
VM goes public with the owner's DNS cutover).
Migration `0024_switch_client_tiles_to_production` updates an installed tile when
its staging name and URL match, with or without a trailing slash in the URL, and
the production tile name is available. It replaces the original seed description
and preserves custom descriptions. Reversing the migration keeps these changes.

Migration `0025_service_category` adds the `category` column with a database
default of the empty string, so code without the field (a worker still running
during the deploy, or a rollback) can still create services. Migration
`0026_assign_seed_service_categories` then puts installed tiles into their
dashboard groups, but only tiles without a category whose URL is exactly a seed
URL, current or historical (such as the Logyard dashboard from migration `0014`,
qBittorrent's original `https://torrent.wersdörfer.de`, both spellings of the
GoToSocial URL, or the Heis and Marina staging URLs). Seeds without a URL
(RustFS and Minecraft) are matched by their exact name and an empty URL. The
comparison is exact, including case. The migration cannot tell who created a
tile: an uncategorized tile the owner added with exactly a seed URL joins that
seed's group, and an uncategorized tile with any other URL stays under
**Sonstiges**. A tile that already has a category keeps it, whatever its URL. Assigned tiles get a
new revision stamp, which also replaces the millisecond stamp that migrations
`0023` and `0024` wrote with the database's `Now()` and that the admin's
stale-form check could not match. The reverse migration keeps the categories;
reversing `0025` drops the column. New
installations get the categories from `add_default_services`, which, as for every
other field, does not change the category of an existing tile.

Migration `0027_add_gesundheit_service` and `add_default_services` add
**Gesundheit** to **Home & Documents** at order 46. The heart icon and link
to `https://gesundheit.home.xn--wersdrfer-47a.de/` are static. Only the
separate site handles sign-in and displays health data. Existing entries
named Gesundheit keep their settings, and reversing the migration retains the tile.

Migration `0028_add_bewerbungen_service` does the same for **Bewerbungen** at order 47, a
link to `https://bewerbung.home.xn--wersdrfer-47a.de/` with a briefcase icon.

Migration `0029_regroup_dashboard_tiles` moves the seeded tiles into the groups
above, gives them the order of their new place and shortens their
descriptions. A tile moves only while it has its seed URL (without a URL: its seed
name) and the group that `0026` to `0028` gave it; a description changes only
while it is the seeded text. The orders and groups named above for earlier
migrations are those before this one. Reversing the migration keeps the new
values. Alltag starts at order 10, Arbeit at 30, Veröffentlichen at 50, Medien &
Spiele at 70 and Technik at 90.

**Plausch** (order 20 in Alltag, `plausch.svg`) is newer and needs no migration: `add_default_services`,
which every deploy runs, creates it. To rename it, change the name in the admin and in the command together,
otherwise the next deploy adds a second tile under the old name.

After copying a missing logo, the command reloads the service under a database
lock and saves only the logo and revision. Owner edits made during copying are
preserved. If another writer has supplied a logo, that logo wins and the command
removes only its own unused allocation (reporting any cleanup failure).
Rows created by historical data migrations are existing services too; since
migration `0029` a fresh installation has the command's groups and order. Corrections to existing defaults require an explicit, narrowly guarded
data migration that preserves owner edits, or an owner edit in the admin; changing
the seed list alone only affects newly created rows.

The command writes all services in one database transaction. Logo files are copied to
`MEDIA_ROOT/services/logos/` while it runs; if the run fails (a logo cannot be stored, a
service cannot be saved), the service changes are rolled back and the logo files stored by
that run are removed again, including a logo that was only partly written (for example when
the disk is full), so a retry does not pile up suffixed copies. Logos that existed
before the run are never touched. This is not a general media cleanup: files orphaned by
other means stay where they are.
The command copies only the size recorded when opening the packaged logo. If the
source ends early, its size or timestamps change during copying, or storage
reports a short write, the command aborts before attaching the logo and removes
that allocation after rollback.

Each logo name is first reserved through the storage, which picks a free name and creates the
file atomically; only names reserved by the failing run are removed, never a file another
upload created in the meantime.

A callback scheduled before the success reporter can fail after commit. The command
still reports that original exception, but preserves every newly allocated logo
referenced by committed rows on the write database. Cleanup checks pending
allocations in one query on that database. If the lookup fails, cleanup keeps
all pending files. If an individual deletion fails, cleanup still tries the
other unreferenced files. Cleanup reports these problems on stderr and preserves
the original exception. A retry preserves the committed services and logos.
This command change takes effect when the updated
command is next run; no automatic rerun is required.

### Inventory logos after an interrupted write

A worker that stops between reserving a logo file and committing its Service
row can leave an empty or partially written file. Run this report with
Homelab's normal settings:

```bash
just manage inventory_service_logos
```

The command scans regular files under `services/logos/` in the Service logo
field's filesystem storage, including subdirectories. It ignores symlinks
and other nonregular entries. It checks the same databases as
admin logo cleanup (see "Logo file cleanup" in `admin.md`): the Service write database
and every other configured alias where the Django router allows Service
migrations. For each file absent from the logo references of all these
databases, it prints the storage key and its age in seconds based on the last
modification time. Inactive services also protect their
referenced logos. The summary line states how many scanned files are
unreferenced and which databases were checked.

After restoring the database and media, check for referenced logos that still
need to be restored:

```bash
just manage inventory_service_logos --include-missing
```

This checks all eligible databases even when the logo directory is empty or
absent. It lists each exact storage key under `services/logos/` that lacks a
scanned regular file once, including keys shared by several services or databases.
The text report labels and counts missing keys separately. JSON adds `missing`
(the count) and `missing_files` (the sorted keys). The age filter applies only
to existing files. Pause uploads for a stable comparison, since a concurrent
upload can briefly appear missing. The command only reports what it finds.

A scheduled check can use the process exit status and save the complete report:

```bash
uv run python manage.py inventory_service_logos --fail-on-missing --format json > logos.json
```

`--fail-on-missing` enables the same reference check as `--include-missing`.
Status 0 means every referenced logo was found, even if orphan files exist.
Status 3 means at least one referenced logo is missing. Both statuses leave
the full report on stdout. An incomplete scan exits with status 1 and writes
its diagnostic to stderr with no report on stdout. With `--include-missing`
alone, a completed scan continues to exit with status 0. Omit Django’s
`--traceback` flag in jobs that use these statuses. It re-raises command errors,
so a missing-logo finding also exits with status 1.

To filter existing files or select JSON output:

```bash
just manage inventory_service_logos --min-age 86400
just manage inventory_service_logos --format json --min-age 86400
```

`--min-age SECONDS` lists only unreferenced files whose age in whole seconds is
at least `SECONDS`, so a file exactly that old is included. The summary line
then adds how many files passed the filter. Without the option every
unreferenced file is listed and the text output is unchanged.

`--format json` prints one JSON object instead of text: `databases` (the
aliases whose references were queried; empty when no file was scanned and neither missing-reference option was used),
`min_age_seconds` (`null` without a filter), `total` (scanned
files), `unreferenced`, `reported` (unreferenced files that passed the filter)
and `files`, a list of `{"name", "age_seconds"}` objects sorted by storage key.
Both formats use the same scan and reference check. Age alone does not prove
that a file can be deleted; the report only lists candidates.

The inventory changes neither files nor rows. It observes the filesystem during
the scan, then streams logo references under the storage prefix in one query per
checked database. Each query reflects a single snapshot, and only exact matches
among the scanned storage keys count as references. Pause
logo uploads and seed runs for a stable report, since an upload in progress may
appear unreferenced until its transaction commits. The report skips entries
that disappear before their metadata is read and queued subdirectories that
disappear before they can be opened. The scan examines at most 10,000 directory
entries. If a queued subdirectory has been replaced by the time it is opened,
the inventory reports an incomplete scan without listing any files and exits
with an error; in JSON mode it prints no object. Exceeding
the limit, a Service write database that is not configured, or another
storage or database error has the same result.
If closing the directory also fails, the inventory reports the original scan
error. A close failure after a successful scan still marks the inventory incomplete.

## Icon Selection Guide

### Icon Categories

**Infrastructure**
- `fas fa-server` - Generic server
- `fas fa-network-wired` - Network services
- `fas fa-shield-alt` - Security/firewall
- `fas fa-chart-line` - Monitoring

**Media & Entertainment**
- `fas fa-film` - Video streaming
- `fas fa-music` - Audio streaming
- `fas fa-images` - Photo galleries
- `fas fa-book` - E-books/reading

**Productivity**
- `fas fa-cloud` - Cloud storage
- `fas fa-calendar` - Calendar services
- `fas fa-tasks` - Task management
- `fas fa-sticky-note` - Notes

**Development**
- `fas fa-code` - Code/IDE
- `fab fa-git-alt` - Git services
- `fab fa-docker` - Containers
- `fas fa-database` - Databases

**Home Automation**
- `fas fa-home` - Smart home
- `fas fa-lightbulb` - Lighting
- `fas fa-thermometer-half` - Climate
- `fas fa-video` - Cameras

### Custom Icons

For services without obvious icons:
1. Search Font Awesome: https://fontawesome.com/search. Only free icons of version 6.4.0 in the styles solid
   (`fas`) and brands (`fab`) work here; see [Icon Files](#icon-files)
2. Use generic alternatives:
   - `fas fa-cog` - Settings/configuration
   - `fas fa-cube` - Generic application
   - `fas fa-external-link-alt` - External service

### Icon Files

The app serves Font Awesome Free itself, so the icons also show without internet access. The files are in
`src/apps/core/static/core/vendor/fontawesome-6.4.0/`, unchanged from the npm package
`@fortawesome/fontawesome-free`: the stylesheet, the solid and brands fonts (WOFF2) and the license. The stylesheet
also names fonts that are not included (regular, v4 compatibility and the TTF variants). To use regular (`far`)
icons, add `fa-regular-400.woff2` from the same package. For another version, add a directory with the new version
number, so browsers do not mix old and new files, and change the path in `base.html`.

## Advanced Management

### Command Line Management

**List all services**:
```bash
just shell
>>> from apps.core.models import Service
>>> Service.objects.all()
```

**Create service**:
```python
>>> Service.objects.create(
...     name="Pi-hole",
...     description="Network-wide ad blocking",
...     url="http://pihole.local/admin",
...     icon="fas fa-shield-alt",
...     order=10
... )
```

**Update service**:
```python
>>> service = Service.objects.get(name="Pi-hole")
>>> service.icon = "fas fa-ban"
>>> service.save()
```

### Export/Import

Follow the [bulk import instructions](#bulk-import) to transfer service records and their logos.

## Service Templates

### Common Service Configurations

**Nextcloud**
```json
{
  "name": "Nextcloud",
  "description": "Personal cloud storage and collaboration",
  "url": "https://cloud.example.com",
  "icon": "fas fa-cloud",
  "order": 100
}
```

**Home Assistant**
```json
{
  "name": "Home Assistant",
  "description": "Smart home automation platform for controlling lights, sensors, and devices",
  "url": "https://homeassistant.home.example.com",
  "icon": "fas fa-home",
  "order": 1
}
```
*Note: Includes default logo when using add_default_services command*

**Portainer**
```json
{
  "name": "Portainer",
  "description": "Docker container management",
  "url": "https://portainer.example.com:9443",
  "icon": "fab fa-docker",
  "order": 50
}
```

## Service Health Monitoring

For general service monitoring, you can use these options.

1. **Visual inspection**: Regularly check dashboard links
2. **External monitoring**: Use tools like Uptime Kuma
3. **Manual checks**: Script to verify URLs:

```python
import requests
from apps.core.models import Service

for service in Service.objects.filter(is_active=True):
    try:
        response = requests.head(service.url, timeout=5)
        print(f"✓ {service.name}: {response.status_code}")
    except:
        print(f"✗ {service.name}: Failed")
```

## Best Practices

1. **Keep URLs Updated**: Services may change ports or addresses
2. **Use HTTPS**: When possible, use secure connections
3. **Document Services**: Use descriptions for important notes
4. **Regular Cleanup**: Remove obsolete services
5. **Consistent Icons**: Use similar icons for related services
6. **Logical Ordering**: Group related services together

## Troubleshooting

### Service Not Appearing

Check:
- Is `is_active` set to True?
- Did you restart the server after adding?
- Are there any validation errors?

### Wrong Display Order

- Tiles are grouped by category first; see [Dashboard Groups](#dashboard-groups)
- Within a group, lower `order` values appear first
- Services with same order sort alphabetically
- Negative values are allowed for priority items

### Icon Not Showing

- Verify Font Awesome class is correct
- Check for typos (e.g., `fa-home` vs `fas fa-home`)
- Ensure the included Font Awesome version (6.4.0, `fas` and `fab` only) has the icon; see [Icon Files](#icon-files)
