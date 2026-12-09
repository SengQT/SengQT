#!/bin/bash
# Publish the fastfetch header (current sakura theme + online/offline) to the `status` branch.
# Usage: presence.sh [online|offline]. Online pushes only on a theme change or every 10 min (heartbeat).
set -euo pipefail
state=${1:-online}
repo=$(cd "$(dirname "$0")/.." && pwd)
theme=$(readlink -f "$HOME/.config/sakura-themes/current")
last="${XDG_CACHE_HOME:-$HOME/.cache}/sengqt-presence"
key="$theme|$state"
if [ "$state" = online ] && [ -f "$last" ] && [ "$(cat "$last")" = "$key" ] &&
   [ $(( $(date +%s) - $(stat -c %Y "$last") )) -lt 600 ]; then
  exit 0
fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
python3 -I "$repo/scripts/build.py" status "$state" "$theme" "$tmp"
# one-commit branch, force-pushed: the repo history never grows
git -C "$tmp" init -q -b status
git -C "$tmp" add -A
git -C "$tmp" commit -qm "$state: $(basename "$theme")"
git -C "$tmp" push -qf "$(git -C "$repo" remote get-url origin)" status
echo "$key" > "$last"
