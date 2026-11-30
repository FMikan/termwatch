#!/bin/sh
# Run from a git clone: adds Claude View to the app menu (GNOME needs that for notifications), then starts it.
set -e
cd "$(dirname "$0")"
ID=io.github.fmikan.ClaudeView
DATA=${XDG_DATA_HOME:-$HOME/.local/share}
mkdir -p "$DATA/applications" "$DATA/icons/hicolor/scalable/apps"
awk -v exe="\"$PWD/claude-view\"" '/^Exec=/ { print "Exec=" exe " %F"; next } 1' data/$ID.desktop > "$DATA/applications/$ID.desktop"
cp data/$ID.svg "$DATA/icons/hicolor/scalable/apps/$ID.svg"
exec ./claude-view "$@"
