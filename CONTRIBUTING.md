# Contributing

Thanks for helping. Bug reports, ideas and pull requests are all welcome.

## Run it from source

```sh
git clone https://github.com/FMikan/termwatch && cd termwatch
./termwatch              # needs GTK 4.14+, libadwaita 1.5+, VTE 0.76+ (GTK 4 build) and the claude CLI
python3 smoke_test.py    # walks through tabs, grid, hooks, agent panes and state (needs a desktop session)
```

The smoke test uses a throwaway config and its own application id, so it never touches your tabs.

## How the code is laid out

Everything lives in the single file `termwatch`:

- `hook()` and `statusline()` at the top run inside Claude Code (as its hooks and status line) and forward events to the app over D-Bus.
- `Tab` is one terminal (a Claude session, a plain shell or a read-only agent pane) plus its sidebar row.
- `Window` holds the sidebar, the grid, the start screen, notifications and `state.json`.
- `App` wires up actions, shortcuts and preferences.
- `Remote` serves the phone page (`PWA_HTML`, `PWA_JS`) on 127.0.0.1. Its threads reach widgets only through `on_main()`.
- Every tab runs through `tee()` (`termwatch --tee`), which copies its output to fd 3. `Tab.pump` feeds that copy to the tab's `Screen`, a small terminal emulator, in a thread of its own. It must keep reading whatever happens: a full pipe would stop the tab. Text Termwatch prints into a tab goes through `Tab.out()`, so the phone sees it too.

Keep it that way: one file, the standard library and the GNOME stack, no new dependencies.

## Pull requests

- Keep a change focused on one thing, and run `python3 smoke_test.py` before you open the PR.
- If you add a feature, add a check for it to `smoke_test.py`.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/): `feat: …`, `fix: …`, `docs: …`, `perf: …`, `test: …`, `chore: …`.
- Claude Code changes quickly. If something depends on a hook field or CLI flag, say which Claude Code version you tested with.

## Reporting a bug

Open an issue with your distro, `termwatch --version`, `claude --version` and what you did. If a tab misbehaves, the output of running `termwatch` from a terminal helps a lot.
