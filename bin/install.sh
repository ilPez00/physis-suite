#!/usr/bin/env bash
# Install the Physis Suite helper and OWL widgets on this machine.
#
# Run this from the plugin directory (or from the copy under
# ~/.config/omarchy/plugins/io.github.ilpez00.physis after `omarchy plugin add`).
# It writes only under $HOME: the helper, its config, and the widget pack.
#
# Usage: bin/install.sh [--bridge]
#   --bridge  also install+start a user service that serves the read-only
#             bridge on loopback 127.0.0.1:8777 with a generated token.
#             Use an authenticated tunnel (SSH -L or WireGuard) for phone access.

set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
CONFIG_DIR="${CONFIG_DIR:-$HOME/.config/physis-suite}"
WIDGETS_DIR="${WIDGETS_DIR:-$HOME/.config/omarchy-widgets}"
BRIDGE=0
for arg in "$@"; do
  case "$arg" in
    --bridge) BRIDGE=1 ;;
    -h|--help)
      sed -n '2,12p' "${BASH_SOURCE[0]}"
      exit 0
      ;;
    *)
      echo "unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

for bin in python3; do
  command -v "$bin" >/dev/null || { echo "missing dependency: $bin" >&2; exit 1; }
done

mkdir -p "$BIN_DIR" "$CONFIG_DIR" "$WIDGETS_DIR"
if [ -f "$BIN_DIR/physis-suite" ] && cmp -s "$PLUGIN_DIR/bin/physis-suite" "$BIN_DIR/physis-suite"; then
  echo "helper: unchanged"
else
  install -Dm755 "$PLUGIN_DIR/bin/physis-suite" "$BIN_DIR/physis-suite"
  echo "helper: updated"
fi

python3 - "$PLUGIN_DIR" "$CONFIG_DIR/config.json" <<'PY'
import json, os, sys

plugin_dir, config_path = sys.argv[1], sys.argv[2]
try:
    with open(config_path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    if not isinstance(cfg, dict):
        cfg = {}
except (OSError, ValueError):
    cfg = {}

cfg["plugin_dir"] = plugin_dir
cfg.setdefault("world", os.path.expanduser("~/dev/physis-next"))
cfg.setdefault("claims", os.path.expanduser("~/.config/physis-suite/claims.txt"))
cfg.setdefault("replant_store", os.path.expanduser("~/.local/share/physis-suite/replant"))
cfg.setdefault("coherence_url", "")

tmp = config_path + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, indent=2, sort_keys=True)
    fh.write("\n")
os.chmod(tmp, 0o600)
os.replace(tmp, config_path)
PY

"$BIN_DIR/physis-suite" install-widgets --dest "$WIDGETS_DIR"

if [ "$BRIDGE" = "1" ]; then
  TOKEN_FILE="$CONFIG_DIR/token"
  if [ ! -s "$TOKEN_FILE" ]; then
    umask 077
    python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$TOKEN_FILE"
  fi
  chmod 600 "$TOKEN_FILE"
  install -Dm644 "$PLUGIN_DIR/deploy/physis-suite-bridge.service" \
    "$HOME/.config/systemd/user/physis-suite-bridge.service"
  systemctl --user daemon-reload
  systemctl --user enable --now physis-suite-bridge.service
  echo
  echo "bridge: systemd user service active on loopback 127.0.0.1:8777"
  echo "token file: $TOKEN_FILE"
  echo "phone access: use an authenticated tunnel, e.g. ssh -L 8777:127.0.0.1:8777 <desktop>"
  echo "then on the phone run: $PLUGIN_DIR/bin/install-phone.sh --url http://127.0.0.1:8777 --token <token in $TOKEN_FILE>"
  echo "For a direct LAN bridge, use TLS: physis-suite serve --lan --tls-cert CERT --tls-key KEY"
fi

echo
echo "physis-suite installed: $BIN_DIR/physis-suite"
echo "widgets:               $WIDGETS_DIR"
echo "config:                $CONFIG_DIR/config.json"
echo
echo "next:"
echo "  physis-suite status"
echo "  physis-suite tui"
echo "  physis-suite components"
echo "  physis-suite bundle --fetch    # optional: clone the pinned non-next projects"