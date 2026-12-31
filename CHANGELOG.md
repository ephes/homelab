# Changelog

## Unreleased

- Add a tile for Plausch, the team chat, to Alltag, with a logo of its own.
- Update dependencies.
- Serve the Font Awesome icons from this app instead of cdnjs, so the pages are complete without internet access.
  Same version (6.4.0) and appearance. Only the solid (`fas`) and brands (`fab`) fonts are included; regular (`far`)
  icons no longer show. No built-in tile uses one.
- The tests no longer fail because the host is busy: child processes are limited by their own CPU time, and the
  overlapping admin and login requests wait for events instead of deadlines. The seed-migration lane reverses the
  migrations once instead of before every test, and the settings tests share one source copy.
- Troubleshooting no longer tells you to delete `db.sqlite3` when the database is locked, and its production
  check runs with the production settings instead of a debug server. The guides also drop an nginx example,
  shortcuts and a clone button that do not exist here, and say that CI runs only when started by hand.
- Remove `STATICFILES_STORAGE` and `SECURE_BROWSER_XSS_FILTER` from the settings. Django 5.2 ignores both.
- Logo copies are no longer part of the repository (`media/` and `src/media/`), and uploads in a development
  checkout are ignored by Git. `add_default_services` takes the built-in logos from the app's static files;
  a deploy no longer copies two unused Unifi logos into the production media directory.
- Lock sqlparse 0.6.1 and, for the documentation build, docutils 0.23.2 with Sphinx 9.2.0, MyST-Parser 5.2.1
  and Furo 2025.12.19 (CVE-2026-112307, CVE-2026-144963, CVE-2026-144966). The dependency audit is clean again.
- Editing one row in the admin's service list saves only that row. Before, every save rewrote all rows,
  reported all of them as changed, added a history entry to each and made every other open service form
  end in a conflict.
- Tiles without a category appear under "Sonstiges" instead of "Other" on the German start page
  (migration 0030 updates only the help text of the field).
- On a phone the navigation of a signed-in user moves below the title instead of squeezing its labels
  against it. Grey text and the link on the empty start page now meet the WCAG AA contrast of 4.5:1,
  and screen readers get the new-tab note marked as German.
- Show the start page as compact tiles that are links as a whole, two beside each other on a phone and
  five on a wide screen, instead of large cards with an "Open Service" button. The page is in German now.
- Group the built-in tiles by use: Alltag, Arbeit, Veröffentlichen, Medien & Spiele and Technik, with short
  descriptions (migration 0029). Tiles the owner regrouped or described keep that.
- Add a Bewerbungen link under Home & Documents. The start page shows no data from it.
- Add a Gesundheit link under Home & Documents. The start page shows no health data.

- granian 2.8.10, watchfiles 1.3.0, MarkupSafe 3.0.4 and PyYAML 6.0.4, which
  ship CPython 3.15 wheels (the deploy's frozen sync installs the dev group too,
  so the locked 3.0.3 and 6.0.3 would have needed source builds on the host):
  production runs Python 3.15.3. Django 5.2.20 stays: it does not list Python 3.15 (Django 6.1.3 is the
  first that does); the suite passes on 3.15.3, and Django sites on 5.2 and 6.0
  run on 3.15.2 since November.

- The Minecraft tile now shows a service failure and offers a manual start. A normal stop still shows **Aus**.

- Add `inventory_service_logos --fail-on-missing` for scheduled checks. It
  writes the full inventory and exits with status 3 when referenced logos are missing.

- After a restore, run `inventory_service_logos --include-missing` to list and
  count missing referenced logo keys in text or JSON, even with empty storage.

- Export services with `dumpdata --natural-primary core.service` to transfer them between installations.
  Importing the fixture updates existing services by name and creates missing ones. Copy uploaded logos separately
  without overwriting existing files. Older fixtures without `--natural-primary` still load and match by numeric ID.

- Preview new default services, retained entries and logo additions with
  `add_default_services --dry-run` before updating the database or logo storage.

- `inventory_service_logos` takes `--min-age SECONDS` to list only
  unreferenced logo files at least that old (the exact limit included) and
  `--format json` for a machine-readable report with the total, unreferenced
  and reported counts, the checked databases and the listed files. Both
  formats share the scan and the reference check over every routed Service
  database; an incomplete scan still fails without printing a report. The
  default text output is unchanged. The command stays read-only. It now
  fails instead of reporting when the routed Service write database is not
  configured, and it compares logo references exactly without SQL
  `DISTINCT`, which a case- or accent-insensitive collation could merge.

- Accessibility of the connection page and the navigation. The
  connection-info page has no inline styles left; its row labels are
  `<th scope="row">`, its badges and protocol colors now meet the WCAG AA
  contrast of 4.5:1 (before about 2.1:1 to 3.8:1), long values wrap, and the
  card spans the full row instead of forcing a second column on narrow
  screens. Long dashboard group headings wrap as well. Every page starts with
  a "Skip to main content" link that moves focus to the main area, the
  navigation marks the current page with `aria-current`, its icons are hidden
  from screen readers and the logout button is styled by class. Tile logos
  have an empty `alt`, since the service name follows as a heading, and the
  hover lift is off under `prefers-reduced-motion`. The unused `main.py` stub
  and the ignored `[tool.pytest.ini_options]` table in `pyproject.toml` are
  removed; `pytest.ini` remains the pytest configuration.

- Group the dashboard tiles under headings by area. Services get a
  `category` field (admin form, list column, filter, search and inline edit);
  tiles without one appear under "Other", last. Groups follow the order of
  their first tile. Migration `0026` assigns the built-in groups (Home &
  Documents, Operations, Mail & Social, Media & Games, Publishing, Client
  Projects) only to installed tiles whose URL is exactly a current or
  historical seed URL, or for RustFS and Minecraft that carry their exact seed
  name without a URL, and only while they have no category yet; every other
  uncategorized tile stays under "Other" until edited. The
  assigned tiles get a fresh revision stamp, so the admin can again save the
  GoToSocial, Heis and Marina tiles that migrations `0023` and `0024` had
  stamped with millisecond precision. The tile filter hides a group's
  heading while none of its tiles match. `docs/services.md` describes the
  groups instead of the old order-range convention.

- Bring the documentation and recipes up to the pyinfra deployment. README,
  `docs/deployment.md` and `docs/traefik-auth.md` name the ops-deploy modules
  `ops_deploy.services.homelab` and `ops_deploy.services.dns` (run from
  ops-control with `just deploy-one homelab` and `just deploy-one dns`) instead
  of the deleted Ansible playbooks and ops-library roles. The three
  overlapping split-DNS pages are merged into one historical page,
  `docs/split-dns-history.md`. The stale `api.md` and `models.md` are removed;
  the maintained installation, admin, settings and testing pages are now part
  of the Sphinx build, so their cross-links resolve. Their install steps and
  production settings (HSTS, static storage, logging) now match the code.

- Recipes: `dns-split-test` is removed (its host script never existed on
  macmini). `dns-status` no longer calls the retired Pi-hole and shows Unbound,
  its blocklist timer, the DDNS updater and its last summary. `dns-test` and
  `traefik-test` query the punycode name, which `dig` and curl need;
  `dns-test` takes the local answer from the system resolver. Traefik
  recipes reach macmini over Tailscale like the others. `traefik-test` runs
  its three checks (redirect, HTTPS status, Traefik unit over SSH) and exits
  non-zero when any of them fails, where it used to print a hint and exit 0;
  `just --show traefik-test` lists what each check expects. New: `just logs`
  (homelab journal on macmini) and `just docs-check` (`sphinx-build -W`).

- Add a filter field above the dashboard tiles. It narrows the tiles by
  service name and description; `/` focuses it, `Esc` clears it, and a
  "No services match" note is announced when nothing matches. Without
  JavaScript the field stays hidden and all tiles show.

- Give every "Open Service" link a unique accessible name with the service
  name and a new-tab hint, add `rel="noopener noreferrer"`, hide decorative
  icons from screen readers, and add visible `:focus-visible` outlines for
  links, buttons and the filter field.

- Update Django from 5.2.17 to 5.2.20 for the intervening security fixes.
  Homelab now requires at least 5.2.20 within the 5.2 LTS series.

- Update the development dependency filelock from 4.2.1 to 4.4.1 so the
  locked-dependency audit (`pip-audit` over `uv export --all-groups`) is clean
  again. It is not part of the runtime graph.

- Add the dashboard tile "Projekt Verfürth (Staging)" at order 45, linking to
  `https://verfuehrt.staging.django-cast.com/` (the practice website's
  staging deployment). The deploy's seed command adds it to installed
  dashboards; existing tiles are unchanged.

- Filter service logo inventory queries to the storage prefix and match
  references against the scanned keys.

- Preserve the original service logo inventory error if closing the directory
  also fails.

- Mark service logo inventory incomplete when a queued subdirectory has been
  replaced before it can be opened.

- Continue service logo inventory when a queued subdirectory disappears before
  it can be opened.

- Keep reporting service logo inventory when a scanned file disappears before
  its metadata can be read.

- Preserve retired admin logo files while another routed Service database still
  references them.

- Check the same routed Service databases in `inventory_service_logos` as admin
  logo cleanup, so a logo referenced only on another writer is not reported as
  unreferenced.

- Retry Minecraft status after 2.5 seconds when systemd reports an active unit
  but the game port probe cannot confirm readiness.

- Disable Minecraft power controls and retry when a status response is malformed.

- Resume Minecraft status checks after an unconfirmed start or stop command
  without resending the command.

- Recover Minecraft tile status polling after a stalled response or body.

- Point the Projekt Heis and Projekt Marina dashboard tiles to their production
  sites. Migration 0024 updates matching staging tiles when the production tile
  name is available and preserves custom descriptions.

- Add a start and stop switch to the Minecraft dashboard tile with live systemd
  and TCP readiness status. Once systemd marks the unit active, the switch can
  stop the server even while the game port is closed. Production uses
  `minecraft-java.service` by default.

- Remove the Open WebUI and Mailgun Relay dashboard tiles by exact URL. Migration
  0023 also renames the Python Podcast Fediverse tile from Takahe to GoToSocial
  when the name is available after those deletions. It accepts the Fediverse URL
  with or without a trailing slash and preserves custom descriptions.

- Add default tiles for Haushalt, Opaq, Fallakte, Chesslab, Weeknotes, Radarr,
  Sonarr, Prowlarr, Durchreiche and five client project sites.

- Remove the Zellij (studio) tile: Zellij web was retired on 2026-11-27. The
  default services no longer offer it, and migration 0022 deletes an installed
  tile that still links to `https://zellij.home.xn--wersdrfer-47a.de/`.

- Report the committed database and service total when seed output fails,
  preserving the committed logos.

- Read all service logo references for the inventory in one write-database
  query, so the report reflects a single database snapshot on every backend.

- Add a bounded, read-only `inventory_service_logos` command for finding files
  without a Service reference on the write database, including allocations
  left by an interrupted worker.

- Preserve HTTP 304 responses and their validators when closing the unused
  media reader raises an OS error.

- Update the development-only `virtualenv` lock entry (pulled in by
  pre-commit) to 21.14.13 for PYSEC-2026-4402, keeping the locked dependency
  audit clean.

- Continue retiring unreferenced admin logos when logging a failed reference
  lookup or file deletion raises.

- Reject incomplete admin logo uploads before allocating storage and preserve
  the previous logo.

- Preserve the original admin save error and continue logo cleanup when logging
  a failed upload cleanup raises.

- Require autocommit on the Service write database before seeding defaults and
  allocating logos.

- Delete individually confirmed services and retire their logos on the database
  bound to the admin confirmation.

- Validate service names, save new rows and handle logo uploads on the writer
  database for admin add and save-as-new submissions.

- Use the writer database for single-service edit submissions, including row
  lookup, validation, saving and logo cleanup.
- Show the usual admin login error when the throttle budget cannot be reserved.
  Refuse the attempt before checking the password.
- Verify the size and generation of packaged logos before attaching them and
  roll back seeding if a source changes during copying.
- Keep media streaming and ETag revalidation working when the modification
  timestamp cannot be formatted for Last-Modified.
- Limit the connection diagnostics' forwarded-header preview to 256 characters
  while keeping client address selection and classification intact.
- Keep quick-edit row selection, revision checks and saves on the writer
  database while routing ordinary list views as reads.
- Skip nonregular packaged service logos before allocating storage and keep the
  tile's icon fallback.
- Refuse admin login with the usual form error when the throttle refund fails
  after a correct password, even if logging the database error also fails.
  Keep the attempt charged in every budget.
- Keep bounded cleanup of expired login budgets when a full budget refuses an
  attempt and its charges are rolled back.
- Capture the default-service total inside the seed transaction so deferred
  output reflects that run and a count failure rolls back the seed.
- Check pending seed logo references in one query and retain the files if the
  lookup fails.
- Index stored service logo names for exact and bulk cleanup lookups. Apply
  migration `0021_service_logo_file_index` to add the index.
- Roll back default-service seeding when storage reports a short logo write and
  remove the partial file.
- Reject admin logo uploads when storage reports a short write, preserving the
  old logo and removing the partial file.
- Keep committed admin logo uploads when a callback fails after the writer
  transaction commits.
- Check shared logo references in one post-commit query after bulk admin deletion.

- Cover quick-edit retries after validation errors to ensure stale revisions
  still prevent the entire batch from saving.

- Warn when a default service falls back to its icon because the packaged logo is missing. FastDeploy
  no longer names a logo that was never packaged, so a default seed run stays quiet.

- Continue cleaning up unused seed logos and preserve the original seed error if stderr fails.

- Show the Tailscale badge for tailnet IPv6 and IPv4-mapped tailnet addresses in connection diagnostics.

- Keep newer login charges when an earlier successful password check clears its username/address budget.
  Migration `0020_login_throttle_charge_sequence` gives the new counter a database default, so
  workers still running the previous code during a deploy (or after a rollback) keep recording failures.

- Mark connection diagnostics private and no-store so each request gets its own report.

- Report default-service and logo seed results only after the database commits.

- Limit failed admin logins within 15 minutes: 5 per username and client
  address, 30 per client address and 100 per network (IPv4 /24, IPv6 /64;
  Tailscale addresses excepted) (`apps.core.login_throttle`, migration
  `0019_login_throttle_bucket`). LAN and Tailscale clients reach the admin login
  without Traefik basic auth, so password guessing was unlimited. Attempts are
  charged atomically before the password check; the client address is the one
  Traefik appended to `X-Forwarded-For`. A used-up network budget refuses every
  address in that network (Tailscale logins still work). Existing sessions
  stay valid.
- Production trusts no extra CSRF origins: the `https://*.home.wersdoerfer.de`
  wildcard (and its host entry) is gone; same-origin requests never needed it.
- Pin the Font Awesome stylesheet from cdnjs with Subresource Integrity
  (`crossorigin="anonymous"`, `referrerpolicy="no-referrer"`), so a changed CDN
  file cannot restyle pages or read the logout form's CSRF token.

- Replace the retired MinIO tile with RustFS: the default services offer `RustFS`
  (RustFS logo, no link because RustFS has no web console; the description names
  the S3 API `s3.home…`), and migration `0018_replace_minio_with_rustfs` turns an
  installed MinIO tile that still links to the MinIO console into it, keeping
  owner edits, active status and order. The unused `minio.png` seed logo is gone.

- Refuse media files with more than one hard link (404, also for conditional
  requests), so a second name inside `MEDIA_ROOT` cannot expose an outside file.
- Retire every directory and file descriptor exactly once when a `close()` fails
  while opening media; never retry a released number and keep the original error.

- Bind bulk admin deletion to one signed set of at most 500 displayed service
  revisions on the writer database; refuse the whole batch on changed/missing
  rows or altered selections before audit entries or logo cleanup.

- Bind single-service admin deletion to a signed, expiring displayed revision;
  refuse stale or invalid confirmations before audit entries and logo cleanup.

- Update the documentation parser lock to SoupSieve 4.1 and BeautifulSoup 4.15.0
  for the SoupSieve denial-of-service advisories, including CVE-2026-126190.
  The existing Python 3.12 minimum satisfies SoupSieve's Python 3.11.5 floor.

- Revalidate media with opaque opened-file generation ETags, preserving validators
  and hardening headers on 200/304; date-only requests conservatively return 200,
  and `If-Match`/`If-Unmodified-Since` are ignored instead of answering 412.
- Limit admin logo uploads to 1 MiB using declared and actual byte checks;
  preserve existing rows/logos on refusal and compensate partial storage copies.

- Docs: the OpsGate tile is inactive in production since OpsGate's retirement
  (2026-11-10); `add_default_services` keeps that status on later deploys.
- Close raw media descriptors when file-wrapper construction fails.
- Cover valid admin quick-edit batches with a second-save database failure,
  full row/revision and cleanup-callback rollback, and a successful retry.
- Preserve owner edits and competing logos made while default-service logos are
  copied; attach only the missing logo and revision and retire unused allocations.
- Return a controlled media 404 when resolving the media root fails.
- Serve media from a verified regular-file descriptor; refuse replacement
  symlinks and changed file identities while preserving internal links,
  conditional requests and hardening headers.
- Protect existing admin logo ownership and rollback/commit behavior with a
  local-only routed, two-database test lane (`just test-admin-logos`).
