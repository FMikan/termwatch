# Claude View

Linux aplikacija za rad s Claude Code-om. Svaki tab je prava `claude` sesija u terminalu, prijavljena tvojim Claude računom (Pro/Max/Team). Tabovi stoje okomito sa strane, ili ih sve otvoriš na jednom ekranu (grid).

## Što radi

- **Okomiti tabovi** sa strane. Naslov taba je tema razgovora koju Claude sam postavi, a ispod piše mapa.
- **Grid**: svi tabovi odjednom na ekranu (`Ctrl+Shift+G`). Klikneš pločicu i tipkaš u nju.
- **Obavijesti** kad Claude:
  - postavi pitanje (prikaže i samo pitanje),
  - traži dopuštenje za alat,
  - završi i čeka tebe.

  Dobiješ desktop obavijest sa zvukom, a tab dobije narančastu točku. Klik na obavijest otvara taj tab. Dok gledaš taj tab, ne dolazi ništa. "Ne ometaj" u GNOME-u gasi i zvuk.
- **Spinner** na tabu dok Claude radi.
- **Tabovi se vraćaju** nakon zatvaranja aplikacije, s istim razgovorom (`claude --resume`).
- **Običan terminal** kao tab (strelica pored `+`), za git, npm i slično.
- Povuci datoteku ili sliku u terminal i zalijepi se njena putanja. `Shift+Enter` daje novi red u poruci. `Ctrl+klik` otvara link.
- Upozorenje prije zatvaranja ako Claude još radi.

## Instalacija (Ubuntu 24.04+ / Debian)

Skini `.deb` s [Releases](https://github.com/FMikan/Claude-view/releases) i instaliraj:

```sh
sudo apt install ./claude-view_*_all.deb
```

Treba ti i Claude Code CLI, ako ga još nemaš:

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

Pri prvom pokretanju Claude u tabu traži prijavu (`/login`) preko preglednika, tvojim Claude računom.

Iz izvornog koda: `./build-deb.sh` napravi `dist/claude-view_<verzija>_all.deb`.

**Fedora**: `sudo dnf install python3-gobject gtk4 libadwaita vte291-gtk4`, zatim pokreni `./claude-view`.
**Arch**: `sudo pacman -S python-gobject gtk4 libadwaita vte4`, zatim pokreni `./claude-view`.

## Prečaci

| | |
|---|---|
| Novi Claude tab (u istoj mapi) | `Ctrl+Shift+T` |
| Claude u odabranoj mapi | `Ctrl+Shift+O` |
| Običan terminal | `Ctrl+Shift+N` |
| Zatvori tab | `Ctrl+Shift+W` |
| Grid / tabovi | `Ctrl+Shift+G` |
| Bočna traka | `F9` |
| Sljedeći / prethodni tab | `Ctrl+PgDn` / `Ctrl+PgUp` |
| Tab 1–9 | `Alt+1` … `Alt+9` |
| Kopiraj / zalijepi | `Ctrl+Shift+C` / `Ctrl+Shift+V` |
| Zoom | `Ctrl++` / `Ctrl+-` / `Ctrl+0` |

`Ctrl+V` ide ravno Claudeu, tako da i dalje lijepi slike iz međuspremnika.

Iz terminala: `claude-view ~/projekt1 ~/projekt2` otvara Claude tab u svakoj mapi.

## Kako rade obavijesti

Aplikacija pokreće `claude --settings '<hookovi>'`. Hookovi (`UserPromptSubmit`, `Stop`, `Notification`, `PreToolUse` za `AskUserQuestion`) pozovu `claude-view --hook`, a on preko D-Busa javi otvorenoj aplikaciji koji tab treba pažnju. Tvoj `~/.claude/settings.json` se ne mijenja.

Stanje (tabovi, grid, zoom, zvuk) je u `~/.config/claude-view/state.json`.
