# Physis Suite

One helper, two frontends: an Omarchy Quickshell bar plugin and a pack of
OWL widgets for Olauncher, on Android.

Physis Suite bundles the audit index of the public Physis projects **except**
`physis-next` (and the same engine repo `physis-engine`). It does not rebuild
or redistribute the active engine. The Physis CLI computes on the desktop; the
phone reads the same data through a read-only LAN bridge.

## Architecture

```
Omarchy desktop                       Omalauncher (Android)
-------------------                  ----------------------
Quickshell bar widget  --->  physis-suite  <---  OWL widgets (7)
manifest.json + BarWidget.qml  helper CLI        status/world/gate/evidence/
     |                       |                   coherence/replay/bundle
     |                       | bridge (loopback HTTP or TLS, Bearer token, read-only)
     +-- physis CLI 1.9.1 ---+----------------------------+
                            (~/.local/bin/physis-suite)
```

The helper is Python 3 standard library only, so it runs on the desktop and
inside Omalauncher's proot Linux. The desktop computes; the phone does not run
the Physis engine (prebuilt releases are linux-x86_64, Omalauncher is arm64).

The JSON envelope is the contract for both frontends and the bridge:

```json
{
  "ok": true,
  "data": { "...": "command-specific" },
  "error": null,
  "generated_at": "2026-12-09T21:00:00Z"
}
```

## Install on Omarchy

```sh
git clone https://github.com/ilPez00/physis-suite.git ~/physis-suite
cd ~/physis-suite
./bin/install.sh
```

Or, after `omarchy plugin add https://github.com/ilPez00/physis-suite.git --enable`, run the copy's installer:

```sh
~/.config/omarchy/plugins/io.github.ilpez00.physis/bin/install.sh
```

Then reload the bar (or log out/in) so the plugin's `BarWidget.qml` registers.
The bar widget: left click opens the terminal dashboard (`physis-suite open-tui`),
right click opens a small quick menu (dashboard, status notification, world
export, close). The old right-click notification is still available from the menu.

Optional bridge for the phone (loopback plus an authenticated tunnel):

```sh
./bin/install.sh --bridge
systemctl --user status physis-suite-bridge.service
```

This installs a user service on `127.0.0.1:8777` with a generated token in
`~/.config/physis-suite/token` (mode 0600). The bridge does not log the token
and no longer accepts it in a URL. For phone access, use an authenticated tunnel
such as `ssh -L 8777:127.0.0.1:8777 <desktop>`, or run a direct LAN bridge only
with TLS: `physis-suite serve --lan --tls-cert CERT --tls-key KEY`.
It is read-only: `/status`, `/world`, `/gate`, `/evidence`, `/coherence`,
`/replant`, `/components`.

Rotate an exposed token with `physis-suite rotate-token`; it writes the token
file atomically with mode 0600 and updates the desktop config, then restart the
bridge (`systemctl --user restart physis-suite-bridge.service`) and update the
phone with `bridge-set --phone`.

## Outside Omarchy (Debian/niri or plain Arch)

The QML bar widget is Omarchy/Quickshell-only. On another desktop, install the helper (`./bin/install.sh`) and run:

```sh
physis-suite open-tui
```

Bind that command to a keybinding or desktop entry. On Arch with Omarchy, use the plugin route above; on plain Arch, use the helper plus a keybinding/desktop-entry route. The QML plugin remains optional and Omarchy-only.

## Install on Olauncher (Android)

1. Copy the whole repository into Omalauncher's Linux home (for example
   `~/physis-suite`). The phone needs `bundle.json` for the bundle widget and
   the helper for the other widgets.
2. In Omalauncher's Linux terminal:

   ```sh
   cd ~/physis-suite
   ./bin/install-phone.sh \
     --url http://127.0.0.1:8777 \
     --token '<paste the token from the desktop>'
   ```

   The `127.0.0.1` URL assumes an SSH/tunnel already forwards that port on the
   phone. For a direct TLS bridge, use the desktop certificate/hostname and make
   sure the phone trusts it. Without `--url/--token`, run
   `physis-suite bridge-set --phone http://<bridge-url> <token>` later. `install-phone.sh` installs the helper and the same OWL widgets under
   `~/.config/omarchy-widgets` and writes `~/.config/physis-suite/config.json`.
   When it is given a URL/token it also sets `prefer_bridge: true`, so all data
   commands (status, world, evidence, components, notify, TUI) read from the
   bridge instead of the phone's local engine. If the bridge is down, those
   commands fail with a bridge error rather than silently falling back to local
   data. To use local mode, set `prefer_bridge` to `false` or remove the bridge
   entry in `config.json`; `bridge-clear` removes the bridge.
3. If the desktop is asleep/off, widgets show `unavailable`; they never hang
   silently (source timeouts are bounded).

The phone config is separate; it never contains a token in the widget files.

## Commands

```sh
physis-suite status --json          # envelope: components and tool health
physis-suite world PATH --json      # world counts; --export FILE; --open HTML
physis-suite gate CLAIMS --json     # verified/refuted/invalid verdict
physis-suite evidence --json        # observation count and corrections
physis-suite coherence --json       # optional shared graph reachability
physis-suite replant --json         # optional replay-store stats
physis-suite components --json      # the pinned bundle index
physis-suite bundle [--fetch|--check]
physis-suite bridge-set [--phone] URL TOKEN
physis-suite bridge-print
physis-suite bridge-clear
physis-suite rotate-token
physis-suite install-widgets [--dest DIR]
physis-suite open-tui
physis-suite tui
physis-suite notify
```

`world` writes `physis-world.html` next to the path by default; `--export FILE`
chooses the file. The bridge and the widgets use the same envelope.

## Bundle

`bundle.json` pins 13 vendorable public projects (Apache-2.0 except
`hermes-physis`, MIT) and lists 9 reference/local-only entries. Licenses that
are not stated are never guessed and are never vendored. `physis-os` is a
local-only workspace, not a public repo.

```sh
physis-suite bundle --fetch    # clone pinned entries at their SHAs
physis-suite bundle --check    # verify vendored state; exits 1 if incomplete
```

Fetching writes under `~/.local/share/physis-suite/vendor` and can be large;
set `PHYSIS_SUITE_DATA_DIR` to put it on external media (for example a USB
disk). Verified on 2026-12-09: all 13 vendored entries were fetched as full
depth-1 trees at their pinned SHAs, and `bundle --check` passes both commits
and declared paths. Full trees are used because cone-mode sparse-checkout
cannot check out root files such as `README.md`.

## License and third-party notice

- This plugin: Apache-2.0. See `LICENSE` and `NOTICE`.
- Third-party projects: see `docs/components.md` and `bundle.json` for the
  pinned license per project. Vendored copies keep their upstream licenses.
- No license is claimed for a project that does not state one.

## Tested vs not tested

Tested on this machine (16 unit/integration tests):

- helper JSON envelope (`ok`/`data`/`error`/`generated_at`) and exit codes;
- world counts, gate missing-claims mapping, evidence after world;
- bridge: 401 without token, 200 with token, `/world` and `/evidence` routes;
- idempotent widget install (reports `installed 0` on rerun);
- `install.sh`/`install-phone.sh` in a throwaway `HOME`, including bridge config;
- `bundle --fetch`/`--check` for all 13 vendored entries into an external data
  directory: full depth-1 trees, pinned SHAs, all declared paths present;
- manifest/QML structural checks, OWL parse+compile with upstream Owl.js,
  `bash -n`, `py_compile`.
- plugin installed from the public URL into Omarchy 4.6.0 and enabled;
  the QML loads without errors, but the bar click/dashboard was not verified.

Not verified here (say so, do not claim):

- Bar click/terminal dashboard in a live Omarchy session. The plugin was
  installed and enabled on Omarchy 4.6.0 and the QML loaded without errors,
  but click behavior/dashboard was not verified.
- OWL runtime/rendering on Olauncher. All 7 files parse and compile with the
  upstream Owl.js parser/compiler (`omalauncher-omarchy-plugin`,
  `owl/VERSION` 1e3aaa7…, Node 22), but the phone tiles/runtime have not run.
- `install.sh --bridge` and the systemd user unit on a real Omarchy session.
- The phone path inside Olauncher (proot) and its bridge.

Run `python3 -m unittest discover -s tests -v` after changes.