# Justfile for homelab project development

# Default recipe - show available commands
default:
    @just --list

# Install dependencies
install:
    uv sync
    uv run pre-commit install

# Run development server
dev:
    uv run python manage.py runserver

# Run tests
test:
    uv run pytest

# Run real file-backed SQLite admin and login-throttle contention tests
test-contention:
    uv run pytest database_tests/test_admin_contention.py database_tests/test_login_throttle_contention.py --create-db

# Apply every committed migration to a fresh isolated database
test-migrations:
    uv run pytest database_tests/test_applied_migrations.py --migrations --create-db

# Verify seed routing and conservative rollback on two temporary databases
test-seed-migrations:
    uv run python -m pytest database_tests/test_seed_migrations.py --ds=database_tests.settings --migrations --create-db

# Verify runtime admin logo ownership on two temporary databases
test-admin-logos:
    uv run python -m pytest database_tests/test_admin_logo_databases.py --ds=database_tests.settings --create-db

# Run specific test
test-one TEST_PATH:
    uv run pytest {{TEST_PATH}} -v

# Run tests with coverage
coverage:
    uv run pytest --cov --cov-report=html --cov-report=term

# Run linting with pre-commit
lint:
    uvx pre-commit run --all-files

# Format code with ruff
format:
    uv run ruff format src tests database_tests
    uv run ruff check --fix src tests database_tests

# Django management commands
manage *ARGS:
    uv run python manage.py {{ARGS}}

# Database operations
db-migrate:
    @just manage makemigrations
    @just manage migrate

# Create superuser
createsuperuser:
    @just manage createsuperuser

# Django shell with extensions
shell:
    @just manage shell_plus --print-sql

# Database shell
db-shell:
    @just manage dbshell

# Collect static files
collectstatic:
    @just manage collectstatic --noinput

# Check Django project for issues
check:
    @just manage check --deploy

# Clean up generated files
clean:
    find . -type f -name "*.pyc" -delete
    find . -type d -name "__pycache__" -delete
    find . -type f -name ".DS_Store" -delete
    rm -rf htmlcov/
    rm -rf .pytest_cache/
    rm -rf .coverage
    rm -rf docs/_build/

# Build documentation
docs:
    cd docs && uv run make clean && uv run make html
    @echo "Documentation built at docs/_build/html/index.html"

# Build documentation and fail on any Sphinx warning
docs-check:
    uv run sphinx-build -E -W --keep-going -b html docs docs/_build/html

# Serve documentation with auto-rebuild
docs-serve:
    cd docs && uv run sphinx-autobuild . _build/html --port 8001

# Open documentation in browser
docs-open: docs
    open docs/_build/html/index.html

# Deploy to macmini via ops-control
deploy:
    cd ../ops-control && just deploy-one homelab

# Remove homelab service from macmini
remove:
    cd ../ops-control && just remove-one homelab

# Help for common tasks
help:
    @echo "Common tasks:"
    @echo ""
    @echo "Development:"
    @echo "  just dev          # Start development server"
    @echo "  just test         # Run tests"
    @echo "  just lint         # Run linting"
    @echo "  just shell        # Django shell"
    @echo ""
    @echo "Database:"
    @echo "  just db-migrate   # Create and apply migrations"
    @echo "  just db-shell     # Database shell"
    @echo ""
    @echo "Documentation:"
    @echo "  just docs         # Build HTML documentation"
    @echo "  just docs-check   # Build docs, fail on any warning"
    @echo "  just docs-serve   # Serve docs with auto-rebuild"
    @echo "  just docs-open    # Build and open docs in browser"
    @echo ""
    @echo "Deployment:"
    @echo "  just deploy       # Deploy app via ops-control"
    @echo "  just remove       # Remove app from macmini"
    @echo "  just logs         # Show homelab logs on macmini"
    @echo ""
    @echo "DNS and Traefik (DNS is deployed by ops-control):"
    @echo "  just dns-test     # Test DNS resolution"
    @echo "  just dns-status   # Show DNS state on macmini"
    @echo "  just traefik-test # Test the Traefik route"
    @echo "  just traefik-logs # Show Traefik logs on macmini"

# Show how home.wersdörfer.de resolves publicly and through this machine's resolver
dns-test:
    @echo "Public answer (1.1.1.1, the WAN address):"
    @dig +short home.xn--wersdrfer-47a.de @1.1.1.1
    @echo ""
    @echo "This machine's system resolver, as applications see it (LAN: 192.168.178.94, Tailscale: macmini's tailscale address):"
    @python3 -c 'import socket; print("\n".join(sorted({a[4][0] for a in socket.getaddrinfo("home.xn--wersdrfer-47a.de", 443, socket.AF_INET)})))'
    @echo ""
    @echo "DNS on macmini is deployed by ops-control: cd ../ops-control && just test-dns macmini"

# Show the state of Unbound, its blocklist timer and the dynamic DNS updater on macmini (read-only)
dns-status:
    ssh root@macmini.tailde2ec.ts.net "systemctl is-active unbound unbound-blocklist.timer ddns-update.timer ddns-status-endpoint; systemctl status unbound --no-pager | head -5; jq .summary /var/lib/ddns/status.json"

# Test the Traefik route for home.wersdörfer.de and show Traefik's state on macmini
# Test the Traefik route for home.wersdörfer.de and Traefik's state on macmini
traefik-test:
    #!/usr/bin/env bash
    # Runs three checks and exits non-zero at the end if any of them failed:
    # 1. http://home.xn--wersdrfer-47a.de/ answers 301, 302, 307 or 308 with a
    #    redirect to exactly https://home.xn--wersdrfer-47a.de/;
    # 2. that HTTPS URL answers 200 (LAN, Tailscale) or 401 (public address);
    # 3. `systemctl status traefik` over SSH to macmini succeeds, which needs
    #    SSH to work and the unit to be active.
    url=https://home.xn--wersdrfer-47a.de/
    failed=0
    echo "1. HTTP redirect:"
    result=$(curl -sS -o /dev/null --max-time 10 -w '%{http_code} %{redirect_url}' http://home.xn--wersdrfer-47a.de/) || failed=1
    echo "   ${result:-no response}"
    case "$result" in
        "301 $url" | "302 $url" | "307 $url" | "308 $url") ;;
        *) echo "   expected a redirect to $url"; failed=1 ;;
    esac
    echo "2. HTTPS:"
    code=$(curl -sS -o /dev/null --max-time 10 -w '%{http_code}' "$url") || failed=1
    echo "   ${code:-no response}"
    case "$code" in
        200 | 401) ;;
        *) echo "   expected 200 (LAN, Tailscale) or 401 (public address)"; failed=1 ;;
    esac
    echo "3. Traefik status on macmini:"
    ssh root@macmini.tailde2ec.ts.net "systemctl status traefik --no-pager --lines 10" || failed=1
    exit "$failed"

# View Traefik logs
traefik-logs:
    ssh root@macmini.tailde2ec.ts.net "journalctl -u traefik -n 50 --no-pager"

# View homelab application logs on macmini
logs:
    ssh root@macmini.tailde2ec.ts.net "journalctl -u homelab -n 100 --no-pager"
