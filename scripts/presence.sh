#!/bin/bash
# Publish the fastfetch header (current sakura theme + cooking/online/offline) to the `status` branch.
# Usage: presence.sh [online|offline]. Online becomes cooking while Claude Code or an IDE is in use,
# and pushes only when the status, theme or song changes, or every 10 min.
set -euo pipefail
state=${1:-online}
repo=$(cd "$(dirname "$0")/.." && pwd)
theme=$(readlink -f "$HOME/.config/sakura-themes/current")
last="${XDG_CACHE_HOME:-$HOME/.cache}/sengqt-presence"
# same pick as the lyrics app: first player that is Playing
song=""
[ "$state" = online ] && song=$(playerctl -a metadata --format $'{{status}}\t{{artist}}\t{{title}}' 2>/dev/null |
  awk -F'\t' '$1 == "Playing" { print $2 "\t" $3; exit }') || true
ides='code|code-oss|codium|vscodium|cursor|dev\.zed\.zed|jetbrains-.*'
if [ "$state" = online ] && {
  [ -n "$(find "$HOME/.claude/projects" -name '*.jsonl' -mmin -10 -print -quit 2>/dev/null)" ] ||
  hyprctl clients 2>/dev/null | grep -iE "^[[:space:]]*class: ($ides)$" >/dev/null
}; then
  state=cooking
fi
key="$theme|$state|$song"
if [ "$state" != offline ] && [ -f "$last" ] && [ "$(cat "$last")" = "$key" ] &&
   [ $(( $(date +%s) - $(stat -c %Y "$last") )) -lt 600 ]; then
  exit 0
fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
python3 -I "$repo/scripts/build.py" status "$state" "$theme" "$tmp" "$song"
# one-commit branch, force-pushed: the repo history never grows
git -C "$tmp" init -q -b status
git -C "$tmp" add -A
git -C "$tmp" commit -qm "$state: $(basename "$theme")"
git -C "$tmp" push -qf "$(git -C "$repo" remote get-url origin)" status
echo "$key" > "$last"
