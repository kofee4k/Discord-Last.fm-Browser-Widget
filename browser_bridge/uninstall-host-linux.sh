#!/usr/bin/env bash
set -euo pipefail

config_root="${XDG_CONFIG_HOME:-$HOME/.config}"
data_root="${XDG_DATA_HOME:-$HOME/.local/share}/lastfm-discord-widget"
host_name="com.kofee4k.lastfm_widget.json"

rm -f "$config_root/google-chrome/NativeMessagingHosts/$host_name"
rm -f "$config_root/chromium/NativeMessagingHosts/$host_name"
rm -f "$HOME/.mozilla/native-messaging-hosts/$host_name"
rm -f "$data_root/lastfm_widget_host.py"
rmdir "$data_root" 2>/dev/null || true

echo "Removed the Last.fm native host registration from Chrome, Chromium, and Firefox."
echo "Saved browser captures were left untouched."
