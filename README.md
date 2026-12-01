# Claude View

**A Linux desktop terminal for [Claude Code](https://github.com/anthropics/claude-code), built for running several sessions at once.**

Vertical tabs, a grid view, live panes for subagents, and a desktop notification the moment Claude needs you.

[![Release](https://img.shields.io/github/v/release/FMikan/Claude-view)](https://github.com/FMikan/Claude-view/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Linux](https://img.shields.io/badge/platform-Linux-informational)
![GTK 4](https://img.shields.io/badge/GTK-4%20%2B%20libadwaita-4a86cf)

![Claude View: a Claude Code session with two subagents working in live panes next to it](docs/screenshot.png)

## Why

Claude Code works best with several sessions running in parallel: one refactoring, one writing tests, one exploring a bug in its own worktree. In a regular terminal you keep cycling through tabs to find the one that is waiting for an answer.

Claude View keeps every session in a sidebar, shows which one is working and which one is waiting, opens a live pane for every subagent, and pings you when a session needs you.

## Features

**Sessions**
- Every tab runs the real `claude` CLI, signed in with your own Claude account. Nothing is proxied or re-implemented.
- The sidebar shows each conversation's topic, folder, git branch (`main*` means uncommitted changes, `↑2 ↓1` commits ahead of / behind upstream) and how full its context is.
- **New session with options** (`Ctrl+Shift+S`): folder, model, permission mode, effort, a git worktree, a first message, and up to 6 parallel copies, each in its own worktree, side by side in the grid.
- **Quick switcher** (`Ctrl+Shift+K`): type part of a name to jump to an open tab or resume a recent conversation.
- Restored tabs start when you first open them, so twenty tabs don't start twenty sessions at once. The app remembers the selected tab and the window size.
- Closed a tab by mistake? The toast has **Reopen**.
- The start screen lets you choose before anything runs: open a folder, restore last time's tabs (`claude --resume`), or resume one of your recent conversations from any folder.
- Start a session in a fresh **git worktree** (`claude -w`), so parallel sessions never touch the same files.
- Resume any past conversation from Claude's own picker.
- Plain shell tabs for git, builds and dev servers.
- Rename, pin, color and drag tabs to reorder them. Right-click a tab to open a terminal in its folder or open a pull request (GitHub CLI).
- **Changes** (`Ctrl+Shift+D`): the tab's uncommitted git diff in its own window, refreshed after every Claude turn. Select lines and **Ask Claude About Selection** pastes them into the conversation.

**Live subagent panes**
- When Claude starts subagents, each one gets its own pane next to the main session.
- Each pane streams what that agent does: tool calls, commands, results and text.
- In the sidebar, agents sit under their parent tab with a spinner, then a checkmark when they finish.
- Next to the main tab you see up to three agents, running ones first; the rest are a click away in the sidebar.

**Notifications**
- A desktop notification when Claude asks a question (the question is in the notification), needs permission, finishes (with its last message), or stops on an error such as a usage limit. "Finished" waits for background agents.
- **Allow / Deny** right in the permission notification, without switching windows.
- An orange dot when Claude is blocked on you, a green one when it has finished, and a count badge on the dock icon (Ubuntu Dock, Dash to Dock, Plank). `Ctrl+Shift+A` jumps to the next tab waiting for you.
- Your plan's usage limits (5-hour and 7-day) in the header bar.
- Clicking the notification jumps to the tab.
- Stays quiet while you are looking at that tab, and respects GNOME's Do Not Disturb.

**Grid**
- `Ctrl+Shift+G` puts your sessions side by side. Tick which tabs to include.

**A proper terminal**
- Built on VTE, the engine behind GNOME Terminal.
- Nerd Font by default.
- Search with `Ctrl+Shift+F`.
- `Shift+Enter` for newlines.
- Drop a file or image to paste its path.
- `Ctrl+click` opens links.
- Light, dark or system theme.

## Install

### Ubuntu 24.04+, Debian 13+, Linux Mint 22+, Pop!_OS 24.04+

Download the `.deb` from [Releases](https://github.com/FMikan/Claude-view/releases) and install it:

```sh
sudo apt install ./claude-view_*_all.deb
```

### Fedora

```sh
sudo dnf install python3-gobject gtk4 libadwaita vte291-gtk4
git clone https://github.com/FMikan/Claude-view && cd Claude-view && ./install-desktop.sh
```

### Arch

```sh
sudo pacman -S python-gobject gtk4 libadwaita vte4
git clone https://github.com/FMikan/Claude-view && cd Claude-view && ./install-desktop.sh
```

On Fedora and Arch, `install-desktop.sh` adds Claude View to the app menu (in `~/.local/share`). GNOME only shows notifications from apps that have a menu entry, so run it once even if you start Claude View from the terminal.

### Claude Code

You also need the Claude Code CLI:

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

The first time you open a tab, run `/login` in it and sign in with your Claude account in the browser.

**Requirements:** Python 3.10+, GTK 4.14+, libadwaita 1.5+, VTE 0.76+ (GTK 4 build).

## Usage

| Action | Shortcut |
|---|---|
| New Claude tab in the same folder | `Ctrl+Shift+T` |
| Claude in another folder | `Ctrl+Shift+O` |
| Resume a conversation | `Ctrl+Shift+R` |
| Plain terminal | `Ctrl+Shift+N` |
| Close tab | `Ctrl+Shift+W` |
| Grid / tabs | `Ctrl+Shift+G` |
| Sidebar | `F9` |
| Next / previous tab | `Ctrl+PgDn` / `Ctrl+PgUp` |
| Jump to tab 1–9 | `Alt+1` … `Alt+9` |
| New session with options | `Ctrl+Shift+S` |
| Find a tab or conversation | `Ctrl+Shift+K` |
| Next tab waiting for you | `Ctrl+Shift+A` |
| Changes (git diff) | `Ctrl+Shift+D` |
| Find in terminal | `Ctrl+Shift+F` |
| Copy / paste | `Ctrl+Shift+C` / `Ctrl+Shift+V` |
| Zoom | `Ctrl++` / `Ctrl+-` / `Ctrl+0` |
| Preferences | `Ctrl+,` |

- Right-click a tab to rename, pin or color it, and drag it to reorder.
- `+` asks which folder to open Claude in. The arrow next to it opens a session in the same folder, in a new git worktree, from a past conversation, or as a plain shell.
- `Ctrl+V` goes straight to Claude, so pasting images from the clipboard still works.
- `claude-view ~/project-a ~/project-b` skips the start screen and opens a Claude tab in each folder, next to last time's tabs.
- If `claude` fails (for example, a conversation that can no longer be resumed), the tab stays open with the error. Press Enter to start it again.

## How it works

Claude View is a single Python file on top of GTK 4, libadwaita and VTE.

```
claude (in a tab) ──hook──▶ claude-view --hook ──D-Bus──▶ Claude View ──▶ tab status, notification, agent pane
```

- Each Claude tab is started as `claude --settings '<hooks>'`.
- The hooks call `claude-view --hook`, which forwards the event over D-Bus to the running app:
  - `UserPromptSubmit`, `Stop`, `StopFailure`, `Notification` and `PreToolUse` for `AskUserQuestion` drive the tab status and notifications.
  - `SessionStart` tracks the session folder.
  - `SubagentStart` and `SubagentStop` open and close agent panes.
  - `PermissionRequest` puts Allow / Deny on the notification. The hook doesn't answer; the buttons press `1` or `Esc` in the tab, and only while the permission dialog is on screen.
- The status line command (`claude-view --statusline`) passes context use and usage limits to the app, then runs your own status line from your settings and prints its output, so it looks the same as before.
- Agent panes follow the transcript that Claude Code writes for every subagent (`~/.claude/projects/…/subagents/agent-<id>.jsonl`).
- Your `~/.claude/settings.json` is never modified.

State (tabs, grid, font, theme, sound) lives in `~/.config/claude-view/state.json`.

## Development

```sh
./claude-view            # run from source
python3 smoke_test.py    # walks through tabs, grid, hooks, agent panes and state (needs a desktop session)
./build-deb.sh           # builds dist/claude-view_<version>_all.deb
```

Pushing a `v*` tag builds the `.deb` and publishes a GitHub release.

## Roadmap

- Flatpak and AppImage packages
- Sessions that keep running when the window closes (`claude --bg`)
- Translations

Ideas, issues and pull requests are welcome.

## License

[MIT](LICENSE)

Claude View is an independent project. It is not affiliated with or endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.
