#!/bin/sh
# Builds dist/termwatch_<version>_all.deb
set -e
cd "$(dirname "$0")"
ID=io.github.fmikan.Termwatch
V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' termwatch)
D=$(mktemp -d)/termwatch
install -Dm755 termwatch "$D/usr/bin/termwatch"
sed -i "1s|.*|#!/usr/bin/python3|" "$D/usr/bin/termwatch"  # the system python has gi, a venv first in PATH may not
install -Dm644 data/$ID.desktop "$D/usr/share/applications/$ID.desktop"
install -Dm644 data/$ID.svg "$D/usr/share/icons/hicolor/scalable/apps/$ID.svg"
mkdir -p "$D/DEBIAN" dist
cat > "$D/DEBIAN/control" <<CTL
Package: termwatch
Version: $V
Architecture: all
Maintainer: FMikan <fmikan@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), gir1.2-vte-3.91
Recommends: gnome-session-canberra, python3-cryptography
Conflicts: claude-view
Replaces: claude-view
Section: devel
Priority: optional
Homepage: https://github.com/FMikan/termwatch
Description: Run many Claude Code sessions and know which one needs you
 Every tab is a real Claude Code session (or a plain shell). Tabs sit in a
 vertical sidebar or side by side in a grid. Subagents get live panes next
 to the main session. A desktop notification tells you when Claude asks a
 question, needs permission (with Allow and Deny buttons) or finishes.
 Formerly called Claude View. Requires the Claude Code CLI (claude); you
 sign in with your own Claude account. Not affiliated with Anthropic.
CTL
dpkg-deb --build --root-owner-group "$D" "dist/termwatch_${V}_all.deb"
