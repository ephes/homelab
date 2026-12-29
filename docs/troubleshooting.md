# Troubleshooting

## Common Issues

### Port Already in Use
```bash
lsof -ti:8000 | xargs kill -9
# Or use different port
just manage runserver 8001
```

### Database Errors
```bash
# Missing tables
just db-migrate
```

For `database is locked`, see [Database Locked](#database-locked). Never delete
`db.sqlite3` for that: it holds every tile, account and history entry.

### Static Files Not Loading
```bash
# Development: use the local settings (DEBUG is on there; it is not an
# environment variable). manage.py selects them by default.
export DJANGO_SETTINGS_MODULE=config.settings.local

# Production
just collectstatic
```

### Module Not Found
```bash
just install
# Or
uv sync
```

## Production Issues

### Service Does Not Start
```bash
sudo systemctl status homelab
sudo journalctl -u homelab -n 50

# Check the configuration by hand, as the service user and with the production settings
cd /home/homelab/site
sudo -u homelab env DJANGO_SETTINGS_MODULE=config.settings.production .venv/bin/python manage.py check
```

Without `DJANGO_SETTINGS_MODULE`, `manage.py` uses the local settings with debug mode on.
Run as root, it can leave files behind that the service cannot write.

### 500 Errors
1. Check logs: `sudo journalctl -u homelab -f`
2. Verify `ALLOWED_HOSTS` includes your domain
3. Ensure the service runs `config.settings.production` (`DEBUG` is always off there)
4. Run `manage.py check --deploy` on macmini as shown above

### Database Locked
SQLite allows one writer at a time. A request waits 5 seconds for the lock and then fails
with `database is locked`; nothing is damaged, so try again first. If it persists, find
the process that keeps the database open for writing and end that command:

```bash
sudo fuser -v /home/homelab/site/db.sqlite3
```

Do not delete the database. If it is really damaged, restore a backup from ops-control
(`just restore homelab`).

## Admin Issues

### Can't Login
After several failed attempts, wait 15 minutes first: the login is refused until then even
with the correct password (see [failed-login limit](admin.md#failed-login-limit)). To set a
new password, run `just manage changepassword admin`. To restore admin rights:

```bash
just manage shell
>>> from django.contrib.auth.models import User
>>> u = User.objects.get(username='admin')
>>> u.is_staff = True
>>> u.is_superuser = True
>>> u.save()
```

On macmini, run both through `manage.py` as shown under
[Service Does Not Start](#service-does-not-start).

### Missing Styles
```bash
just collectstatic
# Whitenoise serves /static/ and reads the file list at startup: restart the app
```

## Quick Fixes

| Issue | Solution |
|-------|----------|
| Import errors | `export PYTHONPATH=$PYTHONPATH:$(pwd)/src` |
| CSRF token missing | Add `{% csrf_token %}` to forms |
| Permission denied | `sudo chown -R homelab:homelab /home/homelab/site` |
| High memory | Lower the gunicorn `workers` setting in the ops-control homelab deploy (default 4) |

## DNS Issues

### Fritz!Box and Umlaut Domains (IDN) in DNS-Rebind Protection

#### The Problem
When using a Fritz!Box as DNS proxy in the home network, it enforces **DNS-Rebind protection**.  
This means DNS responses that resolve to **private IP addresses** (e.g. 192.168.x.x) are suppressed unless explicitly allowed.

If you use domains with **umlauts (IDN / Internationalized Domain Names)** such as:
```
paperless.home.wersdörfer.de
```

the Fritz!Box **cannot match these domains directly** in the DNS-Rebind exception list.  
That is because DNS queries are transmitted internally in **punycode** form, not in UTF-8.

#### Example
Querying with punycode works:
```bash
$ host paperless.home.xn--wersdrfer-47a.de 192.168.178.1
paperless.home.xn--wersdrfer-47a.de has address 192.168.178.94
```

Querying with umlauts fails:
```bash
$ host paperless.home.wersdörfer.de 192.168.178.1
;; no response
```

#### Solution
Always configure **punycode versions** of your domains in the Fritz!Box
under **Heimnetz → Netzwerk → Netzwerkeinstellungen → DNS-Rebind-Schutz**.

For example, instead of:
- `home.wersdörfer.de`
- `*.home.wersdörfer.de`

use:
- `home.xn--wersdrfer-47a.de`
- `*.home.xn--wersdrfer-47a.de`

#### Notes
- Applications and browsers can still use the **umlaut domain** – they automatically convert it to punycode before doing DNS lookups
- Traefik and Let's Encrypt certificates work fine with the umlaut form
- The Fritz!Box requires punycode exceptions to allow DNS answers pointing to internal IPs
- To convert domains to punycode: `echo "wersdörfer.de" | idn2`

## Getting Help

1. Check logs: `just logs`
2. Run tests: `just test`
3. Django check: `just check`
4. Debug mode: Use `breakpoint()`