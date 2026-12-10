# Physis Suite plugin expansion

Status: plan implemented incrementally in `main`; see the commit that follows this
document for the bridge proxy and bar popup.

## Goal

Keep one plugin ID and one helper, and make the existing surfaces useful without
replacing physis-next:

- Omarchy bar: quick access, not a second dashboard.
- Omalauncher OWL: read-only widgets that use the desktop bridge when configured,
  with a clear fallback/no-bridge behavior.
- Store: a public repo, installable from its URL, with a submission issue and
  maintainer-managed catalog entry.

## Design

### One data path

`physis-suite` remains the shared command/helper. The bridge already serves
read-only JSON for status, world, gate, evidence, coherence, replant, and
components. Add an explicit phone preference rather than making every desktop
command guess:

- Desktop: local data by default.
- Phone: `install-phone.sh --url ... --token ...` sets `prefer_bridge: true`.
- Commands use the bridge when `prefer_bridge` is true and a bridge is configured;
  otherwise they run locally.
- If the bridge is configured but unreachable, the phone command fails instead
  of silently reading stale local data.
- `--open` / `--export` for `world` force the local path because the bridge
  route is a read-only fetch, not an export/open action.

Bridge routes already used: `/status`, `/world`, `/gate`, `/evidence`,
`/coherence`, `/replant`, `/components`.

### Bar

- Left click keeps opening the terminal dashboard.
- Right click opens a small `PopupCard` menu instead of only sending a
  notification.
- Menu actions: open dashboard, notify status, export/open world, close.
- Tooltip documents the two clicks.

### Widgets

All helper data commands honor the phone preference; the OWL widgets do not
need separate command changes. Keep the seven widgets; do not add a large
widget count until the phone path is proven on a real device.

## Implementation order

1. Bridge proxy + phone preference + tests.
2. Bar popup + real Omarchy install/session check.
3. Widgets switched to the phone-aware commands.
4. Docs/installer output/preview/marketplace update.
5. Device smoke test on Omalauncher when available.

## Acceptance

- Fresh desktop install from the repo URL still enables and left-clicks to the
  TUI.
- Phone install with bridge URL/token makes `status`, `world`, `evidence`,
  `components`, and `notify` use the bridge; stopping the bridge makes them fail
  with a clear bridge error.
- Desktop without `prefer_bridge` still reads local data.
- Bar popup opens from right click and its actions run.
- Tests cover bridge auth/routes, phone preference, installer config, and
  widget count/shape.
- No arbitrary commands added to the bridge; token remains required.