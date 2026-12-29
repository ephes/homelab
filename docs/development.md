# Development

## Setup

```bash
git clone <repo>
cd homelab
just install
just db-migrate
just createsuperuser
just dev
```

## Project Structure

```
src/
├── config/         # Django settings
├── apps/           # Applications
│   └── core/       # Main app
tests/              # Test files
docs/               # Documentation
```

## Common Tasks

```bash
# Database
just db-migrate     # Run migrations
just shell          # Django shell
just db-shell       # SQLite shell

# Testing
just test           # Run tests
just coverage       # With coverage
just lint           # Code linting

# Development
just dev            # Start server
just format         # Format code
```

## Adding Features

1. Create/modify models in `src/apps/core/models.py`
2. Run `just db-migrate`
3. Update admin in `src/apps/core/admin.py`
4. Add tests in `tests/`
5. Run `just test`

## Code Style

- Ruff for linting/formatting
- 120 character line length
- Pre-commit hooks run automatically

## Testing

```python
# tests/core/test_models.py
@pytest.mark.django_db
def test_service_creation():
    service = Service.objects.create(name="Test")
    assert service.is_active
```

## Git Workflow

```bash
git checkout -b feature/my-feature
# Make changes
just test
git commit -m "feat: add new feature"
git push origin feature/my-feature
```

## Debugging

- Django Debug Toolbar enabled in development
- Use `breakpoint()` for debugging
- `just dev` logs to the terminal; `just logs` shows the production log

## Development dependency security

The documentation parser uses SoupSieve 4.1.6 with BeautifulSoup 4.15.0 to
address the SoupSieve denial-of-service advisories, including
[CVE-2026-126190](https://github.com/facelessuser/soupsieve/security/advisories/GHSA-mmhr-3c5m-f64f).
SoupSieve requires Python 3.11.5 or newer; Homelab's existing Python 3.12
minimum already meets that requirement. BeautifulSoup's declared SoupSieve
requirement accepts 4.1.6; regression checks cover its public CSS selection APIs.

The November 2026 lock refresh updates filelock to 4.2.1, Starlette to 1.3.1
and virtualenv to 21.14.10, plus virtualenv's required distlib and packaging
versions. Version 21.14.10 also fixes CVE-2026-113713. These findings affect
pre-commit environments and live documentation tooling; they are not evidence of a Django request exploit. Application
requirements and Django's locked version are unchanged. Packaging is shared
with Gunicorn and is updated to satisfy virtualenv's minimum.

The December 2026 refresh updates sqlparse to 0.6.1 and docutils to 0.23.2 (with Sphinx, MyST-Parser and
Furo). Sphinx 9.2 needs Python 3.13, so the lock keeps docutils 0.22.4 for Python 3.12: build the
documentation with 3.13 or newer (`.python-version`). The docutils advisories concern reStructuredText from
untrusted authors, which this project does not render.

After changing this tooling, run the isolated checks in [Testing](https://github.com/ephes/homelab/blob/main/docs/testing.md)
and build the documentation with `uv run --frozen sphinx-build -b html docs docs/_build/html`.

The refreshed frozen lock also passed a synthetic, in-memory live-docs smoke
check: HTML delivery with reload-script injection, websocket connection and a
`refresh` message. No listening socket or external service was used.
