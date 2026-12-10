# Usage

## Dashboard

Access your services at http://localhost:8000 (or your production URL).

### Filtering tiles

The filter field above the tiles narrows them as you type. It matches the
service name and description and ignores case and accents regardless of the
browser language (`verfurth` finds "Verfürth", `strasse` finds "Straße"). With
several words it shows only tiles that contain all of them.

- `/` focuses the filter from anywhere on the page, except while typing in
  another field.
- `Esc` clears the filter; a second `Esc` leaves the field.
- When nothing matches, a "No services match" note appears and is announced
  to screen readers.

The filter needs JavaScript and stays hidden without it; all tiles are then
shown. Filtered-out tiles are only hidden, so the Minecraft power control keeps
polling its status while its tile is not visible.

### Accessibility

Each "Open Service" link names its service for screen readers (for example
"Open Service Grafana (opens in a new tab)"), opens in a new tab with
`rel="noopener noreferrer"`, and links, buttons and the filter field show a
visible outline when focused by keyboard. A "Skip to main content" link
appears as the first keyboard stop, the navigation marks the current page with
`aria-current="page"`, and decorative icons and service logos (shown next to
the service name) are hidden from screen readers. With "reduce motion" set in
the operating system, tiles no longer lift on hover.

## Connection diagnostics

Open `/connection-info/` to see the client address and proxy information for
the current request. The Tailscale badge covers IPv4 and IPv6 tailnet addresses,
including IPv4-mapped IPv6 addresses for the IPv4 range. The response uses
`Cache-Control: private, no-store`.
The forwarded-header preview shows at most 256 characters. For longer headers it
shows an ellipsis and the last 255 characters. Client classification still uses
the proxy-appended rightmost entry from the original header.
Row labels are table row headers, and the connection-type badges and protocol
colors meet the WCAG AA contrast ratio of 4.5:1; the ratios are noted next to
the colors in `style.css`.

## Managing Services

### Via Admin Panel

1. Go to `/admin/`
2. Click Services → Add Service
3. Fill in:
   - **Name**: Service name
   - **URL**: Full URL with https://
   - **Icon**: Font Awesome class
   - **Category**: Dashboard group heading (empty: "Other")
   - **Order**: Display position

### Service Organization

- Tiles are grouped under their category; a group appears where its first tile would
- Lower order numbers appear first
- Use increments of 10 for easy reordering
- Deactivate services to hide temporarily

### Common Icons

| Service | Icon |
|---------|------|
| Cloud Storage | `fas fa-cloud` |
| Media Server | `fas fa-film` |
| Home Assistant | `fas fa-home` |
| Docker | `fab fa-docker` |
| Monitoring | `fas fa-chart-line` |

Find more at [fontawesome.com](https://fontawesome.com/icons)

## Import/Export

```bash
# Export services
just manage dumpdata --natural-primary core.service > services.json

# Import services
just manage loaddata services.json
```

Fixtures exported with `--natural-primary` match services by name; older fixtures match by numeric ID.
Copy uploaded logos separately without overwriting existing files; see
[Bulk Import](services.md#bulk-import).

## Tips

- Always use full URLs with protocol
- Group related services with a shared category
- Use descriptive names and icons
- Test service URLs before adding
