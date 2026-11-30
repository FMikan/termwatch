#!/bin/sh
# Builds dist/claude-view_<version>_all.deb
set -e
cd "$(dirname "$0")"
ID=io.github.fmikan.ClaudeView
V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' claude-view)
D=$(mktemp -d)/claude-view
install -Dm755 claude-view "$D/usr/bin/claude-view"
sed -i "1s|.*|#!/usr/bin/python3|" "$D/usr/bin/claude-view"  # the system python has gi, a venv first in PATH may not
install -Dm644 data/$ID.desktop "$D/usr/share/applications/$ID.desktop"
install -Dm644 data/$ID.svg "$D/usr/share/icons/hicolor/scalable/apps/$ID.svg"
mkdir -p "$D/DEBIAN" dist
cat > "$D/DEBIAN/control" <<CTL
Package: claude-view
Version: $V
Architecture: all
Maintainer: FMikan <fmikan@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), gir1.2-vte-3.91
Recommends: gnome-session-canberra
Section: devel
Priority: optional
Homepage: https://github.com/FMikan/Claude-view
Description: Linux terminal for Claude Code with tabs, grid and notifications
 Every tab is a real Claude Code session (or a plain shell). Tabs sit in a
 vertical sidebar or all on one screen in a grid. Subagents get live panes
 next to the main session. You get a desktop notification when Claude asks a
 question, needs permission or finishes. Tabs and conversations are restored
 after a restart. Requires the Claude Code CLI (claude); you sign in with your
 own Claude account.
CTL
dpkg-deb --build --root-owner-group "$D" "dist/claude-view_${V}_all.deb"
