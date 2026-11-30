#!/bin/sh
# Gradi dist/claude-view_<verzija>_all.deb
set -e
cd "$(dirname "$0")"
ID=io.github.fmikan.ClaudeView
V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' claude-view)
D=$(mktemp -d)/claude-view
install -Dm755 claude-view "$D/usr/bin/claude-view"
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
Description: Claude Code u terminalu s tabovima sa strane i obavijestima
 Svaki tab je Claude Code sesija (ili običan terminal). Tabovi su vertikalno
 sa strane ili svi na jednom ekranu (grid). Kad Claude postavi pitanje, traži
 dopuštenje ili završi, dobiješ obavijest. Tabovi se vraćaju nakon restarta.
 Treba instaliran Claude Code CLI (claude), prijava ide preko tvog Claude računa.
CTL
dpkg-deb --build --root-owner-group "$D" "dist/claude-view_${V}_all.deb"
