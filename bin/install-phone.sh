#!/usr/bin/env bash
# Install the Physis Suite helper and OWL widgets inside Omalauncher's Linux
# (proot) environment, and optionally point the helper at the desktop bridge.
#
# Run this in Omalauncher's Linux terminal (or via its file manager/terminal),
# not on the desktop. It writes only inside the phone's $HOME.
#
# Usage: install-phone.sh [--url http://DESKTOP:8777] [--token TOKEN] [--no-widgets]

set -euo pipefail

PLUGIN_DIR="${PLUGIN_DIR:-$HOME/physis-suite}"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
CONFIG_DIR="${CONFIG_DIR:-$HOME/.config/physis-suite}"
WIDGETS_DIR="${WIDGETS_DIR:-$HOME/.config/omarchy-widgets}"
URL=""
TOKEN=""
WIDGETS=1

while [ $# -gt 0 ]; do
  case "$1" in
    --url) URL="${2:-}"; shift 2 ;;
    --token) TOKEN="${2:-}"; shift 2 ;;
    --no-widgets) WIDGETS=0; shift ;;
    -h|--help)
      sed -n '2,14p' "${BASH_SOURCE[0]}"
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

command -v python3 >/dev/null || { echo "missing dependency: python3 (pacman -S python3)" >&2; exit 1; }
[ -d "$PLUGIN_DIR" ] || { echo "plugin dir not found: $PLUGIN_DIR" >&2; exit 1; }

mkdir -p "$BIN_DIR" "$CONFIG_DIR" "$WIDGETS_DIR"
if [ -f "$BIN_DIR/physis-suite" ] && cmp -s "$PLUGIN_DIR/bin/physis-suite" "$BIN_DIR/physis-suite"; then
  echo "helper: unchanged"
else
  install -Dm755 "$PLUGIN_DIR/bin/physis-suite" "$BIN_DIR/physis-suite"
  echo "helper: updated"
fi

python3 - "$PLUGIN_DIR" "$CONFIG_DIR/config.json" "$URL" "$TOKEN" <<'PY'
import json, os, sys

plugin_dir, config_path, url, token = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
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
if url and token:
    cfg["bridge"] = {"url": url.rstrip("/"), "token": token}
    cfg["prefer_bridge"] = True

tmp = config_path + ".tmp"
with open(tmp, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, indent=2, sort_keys=True)
    fh.write("\n")
os.chmod(tmp, 0o600)
os.replace(tmp, config_path)
PY

if [ "$WIDGETS" = "1" ]; then
  "$BIN_DIR/physis-suite" install-widgets --dest "$WIDGETS_DIR"
fi

echo
echo "physis-suite installed on this device: $BIN_DIR/physis-suite"
echo "widgets: $WIDGETS_DIR"
if [ -n "$URL" ]; then
  echo "bridge:  $URL"
else
  echo "bridge:  not set; run 'physis-suite bridge-set http://DESKTOP:8777 TOKEN'"
fi
echo "try: physis-suite status && physis-suite tui"