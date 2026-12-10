# Homelab Django Project

## Project Overview
The homelab project is a Django application for managing home infrastructure and services. It follows the structure of the homepage project but with several key differences:

- **SQLite** database instead of PostgreSQL (following nyxmon's approach)
- **All code in src/** directory structure  
- **Tests in tests/** at project root (not in app directories)
- **Justfile** for all commands (no commands.py)
- **Single production deployment** to macmini.fritz.box (home.wersdörfer.de)

## Project Structure

```
homelab/
├── docs/                      # Documentation
├── src/                       # All source code
│   ├── config/               # Django configuration
│   │   ├── __init__.py
│   │   ├── settings/
│   │   │   ├── __init__.py
│   │   │   ├── base.py      # Base settings
│   │   │   ├── local.py     # Local development
│   │   │   ├── production.py # Production settings
│   │   │   └── test.py      # Test settings
│   │   ├── urls.py          # URL configuration
│   │   └── wsgi.py          # WSGI config
│   └── apps/                 # Django applications
│       └── core/            # Core homelab app
│           ├── __init__.py
│           ├── apps.py
│           ├── models.py
│           ├── views.py
│           ├── urls.py
│           ├── admin.py
│           ├── migrations/
│           └── templates/
├── tests/                    # All tests
│   ├── __init__.py
│   ├── conftest.py
│   └── core/
│       └── test_views.py
├── manage.py                 # Django management script
├── justfile                  # Development commands
├── pyproject.toml           # Project dependencies
├── uv.lock                  # Locked dependencies
├── .env.example             # Environment template
└── README.md                # Project documentation

```

## Key Configuration Details

### Database
- **SQLite** for all environments (development and production)
- Database file: `db.sqlite3` in project root for development
- Production database in deployment directory

### Deployment
- **Single production environment** (no staging)
- **Host**: macmini.fritz.box
- **Domain**: home.wersdörfer.de
- **Server**: gunicorn (port 10010, systemd unit `homelab`)
- **Static files**: Whitenoise
- **Process management**: systemd
- **Reverse proxy**: Traefik (route `/etc/traefik/dynamic/homelab.yml`)
- **Deploy code**: ops-deploy `src/ops_deploy/services/homelab/` (pyinfra), run
  from ops-control with `just deploy-one homelab` (`just deploy` here); see
  `docs/deployment.md`

### Development Tools
- **uv** for Python package management
- **justfile** for command automation
- **Django 5.x** with modern Python (3.12+)
- **django-environ** for environment configuration

## Environment Variables

Environment variables (see .env.example). The settings read `.env` from the
repository root only (not `src/.env`); exported variables win. `DEBUG` is set
by the settings module (`local` on, `production`/`test` off), not by a variable:

```bash
# Django settings
DJANGO_SETTINGS_MODULE=config.settings.local
DJANGO_SECRET_KEY=your-secret-key-here
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Database (SQLite)
DATABASE_URL=sqlite:///db.sqlite3

# Production-specific
DJANGO_ADMIN_URL=admin/
DJANGO_CACHE_LOCATION=/path/to/cache
```

## Justfile Commands

Main recipes (`just help` and `just --list` show all):

- `just` - Show available commands
- `just dev` - Start development server
- `just test` - Run tests
- `just lint` - Run linting
- `just manage [command]` - Run Django management commands
- `just db-migrate` - Create and apply migrations
- `just shell` - Django shell
- `just docs-check` - Build the docs with `sphinx-build -W`
- `just deploy` / `just remove` - Deploy or remove via ops-control
- `just logs`, `just dns-status`, `just traefik-test` - Read-only checks on macmini

Backups and restores run in ops-control (`just backup homelab`,
`just restore homelab`).

## Development Workflow

1. **Setup**: `just install` to install dependencies
2. **Database**: `just db-migrate` to setup database
3. **Development**: `just dev` to start server
4. **Testing**: `just test` to run tests
5. **Deployment**: `just deploy` to deploy to production

## Testing Strategy

- Tests live in `tests/` directory at project root
- Use pytest with django-pytest
- Separate test settings in `config.settings.test`
- Coverage reports with pytest-cov

## Security Considerations

- Use django-environ for secure environment variable handling
- SQLite database should be excluded from version control
- Production secrets live in ops-control (SOPS); never commit secrets or vault password files here
- HTTPS enforced in production
- Secure headers via Django security middleware

## Notes for Implementation

1. Start with minimal Django project structure
2. Use SQLite from the beginning (no PostgreSQL)
3. Configure Whitenoise early for static files
4. Set up justfile with essential commands
5. Keep deploy code out of this repository: it lives in ops-deploy and ops-control (pyinfra)
6. Ensure proper file permissions for SQLite in production

## DNS and Service Configuration

### Wildcard DNS

The homelab uses **wildcard DNS** for `*.home.wersdörfer.de`. Any subdomain automatically resolves to macmini without manual DNS configuration:

- **LAN clients** (192.168.178.0/24): `*.home.wersdörfer.de` → `192.168.178.94`
- **Tailscale clients** (100.64.0.0/10): `*.home.wersdörfer.de` → macmini's Tailscale address (`tailscale ip -4`, currently `100.93.155.101`)

Traefik handles routing to the correct service based on the hostname.

### Adding New Services

When adding a new service (e.g., `webmail.home.wersdörfer.de`):

1. **Add to Django**: Update `src/apps/core/management/commands/add_default_services.py`
2. **Configure Traefik**: Add routing rules in `/etc/traefik/dynamic/`
3. **No DNS changes needed** - wildcard DNS handles it automatically

`add_default_services` creates missing rows and fills missing logos; it preserves
all existing fields, including rows seeded by historical migrations. Changing an
existing entry in the command does not update installed services. Such corrections
need an explicit data migration guarded to preserve owner edits, or an owner admin
edit. Historical migration ordering may differ from the current seed list; see
`docs/services.md`.

### Infrastructure Details

- **macmini server**: 192.168.178.94 (LAN) / `tailscale ip -4` (Tailscale, currently 100.93.155.101)
- **DNS Stack**: Unbound-only on port 53 (split-horizon views)
- **Domain encoding**: `wersdörfer.de` → `xn--wersdrfer-47a.de` (IDN/Punycode)
- **DNS deploy**: ops-deploy `ops_deploy.services.dns`, `just deploy-one dns` in ops-control
- **Full DNS docs**: See `ops-control/docs/DNS_INFRASTRUCTURE.md`; history in `docs/split-dns-history.md`