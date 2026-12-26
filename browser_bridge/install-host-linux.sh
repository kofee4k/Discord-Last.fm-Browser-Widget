#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: bash install-host-linux.sh <chrome|chromium|firefox> <extension-id>" >&2
  exit 2
}

[[ $# -eq 2 ]] || usage
browser="$1"
extension_id="$2"
command -v python3 >/dev/null 2>&1 || { echo "python3 is required." >&2; exit 1; }

case "$browser" in
  chrome)
    [[ "$extension_id" =~ ^[a-p]{32}$ ]] || { echo "Invalid Chrome extension ID." >&2; exit 2; }
    manifest_dir="${XDG_CONFIG_HOME:-$HOME/.config}/google-chrome/NativeMessagingHosts"
    ;;
  chromium)
    [[ "$extension_id" =~ ^[a-p]{32}$ ]] || { echo "Invalid Chromium extension ID." >&2; exit 2; }
    manifest_dir="${XDG_CONFIG_HOME:-$HOME/.config}/chromium/NativeMessagingHosts"
    ;;
  firefox)
    [[ "$extension_id" == "lastfm-widget-bridge@kofee4k" ]] || { echo "Firefox extension ID must be lastfm-widget-bridge@kofee4k." >&2; exit 2; }
    manifest_dir="$HOME/.mozilla/native-messaging-hosts"
    ;;
  *) usage ;;
esac

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
host_dir="${XDG_DATA_HOME:-$HOME/.local/share}/lastfm-discord-widget"
host_path="$host_dir/lastfm_widget_host.py"
manifest_path="$manifest_dir/com.kofee4k.lastfm_widget.json"

mkdir -p "$host_dir" "$manifest_dir"
install -m 755 "$script_dir/host/linux/lastfm_widget_host.py" "$host_path"
python3 - "$manifest_path" "$host_path" "$browser" "$extension_id" <<'PY'
import json
import os
import sys

manifest_path, host_path, browser, extension_id = sys.argv[1:]
manifest = {
    "name": "com.kofee4k.lastfm_widget",
    "description": "Local Last.fm profile data bridge for Discord widget",
    "path": os.path.abspath(host_path),
    "type": "stdio",
}
if browser == "firefox":
    manifest["allowed_extensions"] = [extension_id]
else:
    manifest["allowed_origins"] = [f"chrome-extension://{extension_id}/"]
with open(manifest_path, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, indent=2)
    handle.write("\n")
PY

echo "Installed native host for $browser."
echo "Profile captures will be saved to $HOME/LastfmDiscordWidget/browser_profile.json"
echo "Restart $browser if the extension was already open."
