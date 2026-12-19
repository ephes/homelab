# Deployment

Homelab is deployed to macmini (`home.wersdörfer.de`) with pyinfra. The deploy
code is the ops-deploy module `ops_deploy.services.homelab`
([ops-deploy](https://github.com/ephes/ops-deploy) `src/ops_deploy/services/homelab/`,
documented in its `docs/services/homelab.md`); ops-control registers it, holds
the inventory and secrets and runs it with `just deploy-one homelab`. This
repository holds only the application; it contains no deploy code, inventory or
secrets.

| What | Where |
|------|-------|
| Deploy, backup, restore and removal code | ops-deploy `src/ops_deploy/services/homelab/` |
| Host settings (`homelab_config()`) | ops-control `pyinfra_support/services.py` |
| Commands and runbook | ops-control `docs/PYINFRA.md`, section `homelab` |
| Django secret key | ops-control `secrets/prod/homelab.yml` (SOPS) |
| Shared basic-auth credentials | ops-control `secrets/prod/traefik.yml` (SOPS) |

The legacy Ansible setup that used to live in `deploy/` (playbooks, an
Ansible Vault `secrets.yml` and its password file) was removed, and so was the
later ops-control playbook with its ops-library role (pyinfra deploys homelab
since 2026-10-21). None of the
values that were in that vault are in use: production reads its Django secret
key and the basic-auth password from ops-control, and the old Gandi token was
retired. Never commit a vault password or any other secret here; `.gitignore`
blocks the usual vault password file names.

## Deploy

The recipes expect ops-control checked out next to this repository
(`../ops-control`). ops-control in turn reads the homelab source from
`$PROJECTS_ROOT/homelab` (by default the directory that contains ops-control):

```bash
just deploy    # cd ../ops-control && just deploy-one homelab
just remove    # cd ../ops-control && just remove-one homelab
```

To preview a deploy without changing the host, and for backups and restores,
work in ops-control:

```bash
cd ../ops-control
just pyinfra-check homelab macmini   # read-only preview
just backup homelab
just restore homelab
```

Away from the LAN, prefix the ops-control commands with
`DEPLOY_USE_TAILSCALE=true` so they reach macmini over Tailscale.

## Rolling out the Gesundheit tile

Use the reviewed Homelab main checkout next to ops-control. Check
`just pyinfra-check homelab macmini` in ops-control before running
`just deploy-one homelab macmini`. Expect a source sync, migrations,
default services and a service restart. Stop for unexpected changes to
the environment, unit or Traefik route. There is no DNS or proxy change.

Migration 0027 adds one missing service by name. The two-database seed test
checks that the reverse keeps the row and a second application preserves edits.
Check the start page from the LAN for a single Gesundheit link under
**Home & Documents** without following it. If an existing tile differs, check
its settings in the admin. To withdraw a newly added tile, deactivate it in
the admin. Redeploying the previous application alone leaves the row visible.
Keep the row so the next seed retains the inactive setting.

## Components on macmini

- **Application**: `/home/homelab/site`, `homelab.service`, gunicorn on
  `127.0.0.1:10010`, SQLite database, environment in `/home/homelab/site/.env`
  (rendered by the deploy; see [configuration](configuration.md)).
- **Traefik**: the shared reverse proxy, deployed by ops-control. The homelab
  deploy writes `/etc/traefik/dynamic/homelab.yml`.
- **DNS** (Unbound split DNS) and **dynamic DNS** (`ddns-update`, RFC 2136):
  the ops-deploy module `ops_deploy.services.dns`, run from ops-control with
  `just deploy-one dns` (see [split DNS history](split-dns-history.md) and
  ops-control `docs/DNS_INFRASTRUCTURE.md`). `just dns-status` here shows the
  state on macmini.

## Basic authentication

Traefik uses the dual router pattern: requests from LAN and Tailscale ranges
reach the app without basic auth, public requests need the shared `*.home`
credentials. See [Traefik authentication](traefik-auth.md).

## Checks

```bash
# Public request without credentials: 401
curl -I https://home.xn--wersdrfer-47a.de/

# Service state on macmini
ssh root@macmini.tailde2ec.ts.net 'systemctl status homelab --no-pager'
ssh root@macmini.tailde2ec.ts.net 'journalctl -u homelab -n 50 --no-pager'
```

## Troubleshooting

- **401 from a public address**: the shared basic-auth password is required
  there. Check the credential, then `/etc/traefik/dynamic/homelab.yml` and
  `journalctl -u traefik`.
- **Application not responding**: `systemctl status homelab`,
  `ss -tlnp | grep 10010`, `journalctl -u homelab -n 100`.
- **Certificate issues**: certificates come from ops-control's certbot and
  Traefik setup; check the Traefik logs.
