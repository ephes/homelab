# AGENTS.md - Homelab Django Project

## Project Overview

Django application (dashboard and admin) for managing home infrastructure and services, served
at `home.wersdörfer.de` from macmini. Compared with the homepage project:

- **SQLite** for all environments (no PostgreSQL)
- **All code in `src/`** (`src/config/` settings and URLs, `src/apps/core/` the app)
- **Tests in `tests/`** at the project root, plus `database_tests/` for real-database checks
- **justfile** for all commands (no `commands.py`)
- **Single production environment** (no staging)

The top-level `homelab/` package is the retired `startproject` layout; importing
`homelab.settings` raises on purpose. Use `config.settings.local|production|test`
(`manage.py` defaults to `local`, `src/config/wsgi.py` to `production`).

Stack: Django 5.2, Python 3.12+ (`.python-version` 3.13), uv, django-environ, Whitenoise.

## Commands

`just help` and `just --list` show all recipes. Main ones:

```bash
just install          # uv sync + pre-commit install
just dev              # runserver
just test             # uv run pytest (tests/, --no-migrations --reuse-db from pytest.ini)
just test-one PATH
just coverage
just lint             # uvx pre-commit run --all-files (ruff + ruff-format)
just format           # ruff format + ruff check --fix on src tests database_tests
just manage ARGS      # manage.py
just db-migrate       # makemigrations + migrate
just shell            # shell_plus --print-sql
just docs-check       # sphinx-build -W (docs/)
```

`database_tests/` is outside `testpaths` and needs its own flags; use the recipes
`just test-contention`, `just test-migrations`, `just test-seed-migrations`,
`just test-admin-logos`.

CI (`.github/workflows/ci.yml`, manual `workflow_dispatch` only) runs pre-commit, ruff check and
format check, `manage.py check`, `makemigrations --check --dry-run`, the contention, migration and
seed-migration `database_tests` and `pytest`, plus a dependency audit. `just test-admin-logos` is a
local-only gate (`docs/testing.md`): run it when you change logo handling.

## Environment

See `.env.example` and `docs/configuration.md`. The settings read `.env` from the repository
root only (not `src/.env`); exported variables win. `DEBUG` is set by the settings module
(`local` on, `production`/`test` off), not by a variable. The settings module itself must be
exported to take effect. Main variables: `DJANGO_SETTINGS_MODULE`, `DJANGO_SECRET_KEY`,
`DJANGO_ALLOWED_HOSTS`, `DATABASE_URL` (default `sqlite:///db.sqlite3`), `DJANGO_ADMIN_URL`,
`DJANGO_CACHE_LOCATION` (production).

## Deployment

This repository holds only the application: no deploy code, inventory or secrets.

- Deploy code: ops-deploy `src/ops_deploy/services/homelab/` (pyinfra); ops-control registers it,
  holds inventory and secrets and runs it with `just deploy-one homelab`. Here, `just deploy` /
  `just remove` call `../ops-control` (`deploy-one` / `remove-one homelab`). See
  `docs/deployment.md`.
- Backups and restores run in ops-control (`just backup homelab`, `just restore homelab`).
- Host macmini (LAN `192.168.178.94`; the justfile reaches it as `root@macmini.tailde2ec.ts.net`).
  There: `/home/homelab/site`, systemd unit `homelab`, gunicorn on `127.0.0.1:10010`,
  Whitenoise for static files, Traefik route `/etc/traefik/dynamic/homelab.yml`.
- Read-only checks from here: `just logs`, `just dns-status`, `just traefik-test`,
  `just traefik-logs`, `just dns-test`.

## Security

- Production secrets live in ops-control (SOPS); never commit secrets or vault password files here
- Keep the SQLite database out of version control
- HTTPS enforced in production; Django security middleware for secure headers

## Services, DNS and Traefik

The homelab uses **wildcard DNS** for `*.home.wersdörfer.de`; any subdomain resolves to macmini:

- LAN clients (192.168.178.0/24) → `192.168.178.94`
- Tailscale clients (100.64.0.0/10) → macmini's Tailscale address (`tailscale ip -4`, currently
  `100.93.155.101`)

Traefik routes by hostname. To add a service (e.g. `webmail.home.wersdörfer.de`):

1. Add it to `src/apps/core/management/commands/add_default_services.py`
2. Add Traefik routing rules in `/etc/traefik/dynamic/`
3. No DNS changes needed

`add_default_services` creates missing rows and fills missing logos; it preserves all existing
fields, including rows seeded by historical migrations. Changing an existing entry in the
command does not update installed services. Such corrections need an explicit data migration
guarded to preserve owner edits, or an owner admin edit. Historical migration ordering may
differ from the current seed list; see `docs/services.md`.

DNS details:

- Unbound-only on port 53 (split-horizon views)
- Domain encoding: `wersdörfer.de` → `xn--wersdrfer-47a.de` (IDN/Punycode)
- DNS deploy: ops-deploy `ops_deploy.services.dns`, `just deploy-one dns` in ops-control
- Full DNS docs: ops-control `docs/DNS_INFRASTRUCTURE.md`; history in `docs/split-dns-history.md`

## Rules

- Keep deploy code out of this repository: it lives in ops-deploy and ops-control (pyinfra).
- Ensure proper file permissions for SQLite in production.
