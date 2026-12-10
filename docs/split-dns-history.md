# Split DNS (history)

> **Historical.** This page records how split DNS for `*.home.wersdörfer.de`
> was first set up in 2025 with Ansible playbooks in this repository's former
> `deploy/` folder. That folder and its recipes (`deploy-split-dns`,
> `deploy-unbound`, `deploy-pihole`, `dns-split-test`) are gone, Pi-hole was
> retired, and the host-side verification scripts were never kept. It replaces
> three earlier pages (implementation plan, setup notes, final guide).
>
> **Current state:** Unbound on macmini is deployed with pyinfra by the
> ops-deploy module `ops_deploy.services.dns`
> ([docs](https://github.com/ephes/ops-deploy/blob/main/docs/services/dns.md)),
> registered in ops-control. In ops-control, `just test-dns macmini` previews
> the deployment and `just deploy-one dns macmini` applies it. The operating
> reference is ops-control `docs/DNS_INFRASTRUCTURE.md`. This repository holds
> no DNS configuration; `just dns-test` and `just dns-status` here only read.

## Goal

Names such as `home.wersdörfer.de` and `paperless.home.wersdörfer.de` should
resolve to macmini's LAN address for clients in the home network and to its
Tailscale address for clients on the tailnet, so the same URLs and the same
Let's Encrypt certificates (terminated by Traefik) work everywhere without
switching a VPN on or off.

## How it was first built

1. **Pi-hole in front of Unbound.** Pi-hole answered on port 53 and forwarded
   to Unbound on port 5335 (`127.0.0.1#5335`, conditional forwarding off).
   Unbound answered the home names from local zones and resolved everything
   else upstream.
2. **Local zones first, views later.** The first working version used plain
   local zones that gave every client the LAN address. Unbound `view:` blocks
   matched by `access-control-view` (`192.168.178.0/24` → LAN view,
   `100.64.0.0/10` → Tailscale view) then returned the address that fits the
   client's network.
3. **Clients.** The Fritz!Box uses macmini as its DNS server. Tailscale's
   admin console has a split-DNS entry for `home.xn--wersdrfer-47a.de` (the
   punycode form) that points at macmini's Tailscale address.

## Lessons that still apply

- **IDN encoding.** `wersdörfer.de` is queried on the wire as
  `xn--wersdrfer-47a.de`. Zones written only with the umlaut did not match,
  which caused the first resolution failures. Use the punycode name in DNS
  configuration and with `dig` (`dig home.xn--wersdrfer-47a.de`).
- **Fritz!Box rebind protection** blocks private answers for public names
  unless the names are excepted, and its exception list matches only the
  punycode form (`home.xn--wersdrfer-47a.de`, `*.home.xn--wersdrfer-47a.de`).
  `echo "wersdörfer.de" | idn2` converts a name.
- **Wildcards.** A wildcard for `*.home` means new services need no DNS change;
  Traefik routes by host name (see [deployment](deployment.md)).
- **Tailscale addresses change.** Read macmini's current address with
  `tailscale ip -4` instead of copying one from old notes.

## What changed since

- Pi-hole was removed. Unbound alone serves port 53 with split-horizon views.
- Deployment moved from this repository's playbooks to ops-control, first with
  the ops-library `dns_deploy` role and, since October 2026, with pyinfra and
  `ops_deploy.services.dns`. That module also runs blocklist refresh and the
  dynamic DNS updater (`ddns-update.timer`, RFC 2136).
