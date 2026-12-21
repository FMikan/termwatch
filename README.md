<p align="center">
  <img src="data/io.github.fmikan.Termwatch.svg" width="88" alt="">
</p>

<h1 align="center">Termwatch</h1>

<p align="center">
  <b>Run many Claude Code sessions on Linux, and always know which one needs you.</b><br>
  Tabs and a grid, a live pane for every subagent, and notifications you can answer.
</p>

<p align="center">
  <a href="https://github.com/FMikan/termwatch/releases/latest"><img src="https://img.shields.io/github/v/release/FMikan/termwatch" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/platform-Linux-informational" alt="Linux">
  <img src="https://img.shields.io/badge/GTK-4%20%2B%20libadwaita-4a86cf" alt="GTK 4 and libadwaita">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#features">Features</a> ·
  <a href="#phone-access">Phone access</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#faq">FAQ</a>
</p>

![Termwatch: three Claude Code sessions working on the same task in parallel git worktrees, side by side in the grid](docs/demo.gif)

## Why

Claude Code is at its best with several sessions at once: one refactoring, one writing tests, one chasing a bug in its own worktree. In a regular terminal you keep cycling through tabs to find the one that is stuck on a question, and you can't see what its subagents are doing.

Termwatch puts every session in one window, shows which ones are working, waiting or done, streams each subagent into its own pane, and taps you on the shoulder when a session needs you. Every tab runs the real `claude` CLI with your own account. Nothing is proxied or re-implemented.

## Features

### Know which session needs you

![Two of three sessions are waiting for a permission answer: their tiles and sidebar dots turn yellow](docs/needs-you.png)

- A desktop notification when Claude asks a question (the question is in it), needs permission, finishes (with its last message) or stops on an error such as a usage limit.
- **Allow or Deny right in the permission notification**, without switching windows. A button only answers the dialog it was sent for; anything else just opens the tab.
- A yellow dot when Claude is blocked on you, a green one when it has finished, and a count on the dock icon. `Ctrl+Shift+A` jumps to the next tab waiting for you.
- How full each tab's context is, next to it in the sidebar.
- Quiet while you are looking at that tab, and respects GNOME's Do Not Disturb.

### Model, limits and cost at a glance

<p align="center"><img src="docs/stats.png" width="420" alt="The header bar's details: account and plan, the tab's model and context, the 5-hour and weekly limits with their reset times, and the cost"></p>

- The header bar shows the model of the tab you are looking at (Opus orange, Sonnet blue, Haiku green), your plan's 5-hour and weekly limits as bars that turn amber at 80% and red at 95%, and what the open tabs have cost.
- Click it for the details: the account and plan Claude Code is signed in with, how full the tab's context is, when each limit resets (`resets in 2h 13m, Wed 00:06`), and the cost of this tab and of all open tabs.
- The cost is what Claude Code reports at API prices. On a Pro, Max or Team plan your subscription covers it.

### Watch every subagent work

![Two subagents reviewing code in live panes next to the main Claude Code session](docs/agents.png)

- Each subagent gets its own pane next to the main session and streams what it does: tool calls, commands, results and text.
- In the sidebar, agents sit under their parent tab with a spinner, then a checkmark.

### Run the same task several times, side by side

<p align="center"><img src="docs/new-session.png" width="520" alt="The New Session dialog: folder, git worktree, parallel copies, model, permissions, effort and a first message"></p>

- **New Session** (`Ctrl+Shift+S`): pick the folder, model, permission mode and effort, start in a fresh git worktree, add a first message, or launch up to six copies, each in its own worktree, side by side in the grid.
- `Ctrl+Shift+G` puts any sessions side by side. Tick which tabs to include, drag the gap between two tiles to resize them, and drag a tile by its title onto another one to move it.

### Jump anywhere, review the diff

<table>
  <tr>
    <td><img src="docs/switcher.png" alt="The quick switcher filtering open tabs and recent conversations"></td>
    <td><img src="docs/changes.png" alt="The Changes window with a tab's git diff and the Ask Claude About Selection button"></td>
  </tr>
</table>

- **Quick switcher** (`Ctrl+Shift+K`): type part of a name to jump to an open tab or resume a recent conversation from any folder.
- **Changes** (`Ctrl+Shift+D`): the tab's uncommitted git diff in its own window, refreshed after every turn. Select lines and **Ask Claude About Selection** pastes them into the conversation.
- The start screen lets you restore last time's tabs or resume a recent conversation before anything runs.

### Your tabs on your phone

![The phone app: the tab list in light, a conversation in dark with Allow and Deny, a tab's terminal, and its uncommitted changes](docs/phone.png)

- Turn on **Phone access** and add Termwatch to your phone's home screen: which tabs work, wait or are done, each tab's and agent's conversation, Allow or Deny, and messages you type to Claude. It looks and feels like an iOS app: light or dark like your phone, or Light, Light Blue, Dark or Dark Blue as you pick in Settings.
- A push notification on your phone when Claude asks for something or finishes, once you've left the computer, and not in your quiet hours. Also when a plan limit passes 90% and when it resets, and when a tab's context passes 85%.
- Swipe a tab for Mute, Close or Allow, hold it to rename it, and look through a tab's uncommitted changes, discard them or commit them. Send Claude a photo or screenshot. Sign in with Face ID.
- Behind your own HTTPS server and a password. See [Phone access](#phone-access).

### And the rest

- The sidebar shows each conversation's topic, folder and git branch (`main*` = uncommitted changes, `↑2 ↓1` = ahead of / behind upstream).
- Restored tabs start when you open them, so twenty tabs don't start twenty sessions. The selected tab and window size are remembered.
- Closed a tab by mistake? The toast has **Reopen**.
- Plain shell tabs, and from any tab's menu a terminal in its folder or a pull request (GitHub CLI).
- Rename, pin, color and drag tabs.
- A proper terminal: VTE (the engine behind GNOME Terminal), Nerd Font by default, search, `Shift+Enter` for newlines, drop a file to paste its path, `Ctrl+click` links, and five themes: System, Light, Light Blue, Dark and Dark Blue. Light and the blue ones look the same whatever GTK theme you have; System and Dark keep yours.

## Install

### Ubuntu 24.04+, Debian 13+, Linux Mint 22+, Pop!_OS 24.04+

Download the `.deb` from [Releases](https://github.com/FMikan/termwatch/releases) and install it:

```sh
sudo apt install ./termwatch_*_all.deb
```

### Fedora

```sh
sudo dnf install python3-gobject gtk4 libadwaita vte291-gtk4
git clone https://github.com/FMikan/termwatch && cd termwatch && ./install-desktop.sh
```

### Arch

```sh
sudo pacman -S python-gobject gtk4 libadwaita vte4
git clone https://github.com/FMikan/termwatch && cd termwatch && ./install-desktop.sh
```

On Fedora and Arch, `install-desktop.sh` adds Termwatch to the app menu (in `~/.local/share`). GNOME only shows notifications from apps that have a menu entry, so run it once even if you start Termwatch from the terminal.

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

- Right-click a tab to rename, pin or color it, and drag it to reorder. In the grid, drag a tile by its title to move it, or the gap between tiles to resize them.
- `+` asks which folder to open Claude in. The arrow next to it opens a session in the same folder, in a new git worktree, from a past conversation, or as a plain shell.
- `Ctrl+V` goes straight to Claude, so pasting images from the clipboard still works.
- `termwatch ~/project-a ~/project-b` skips the start screen and opens a Claude tab in each folder, next to last time's tabs.
- If `claude` fails (for example, a conversation that can no longer be resumed), the tab stays open with the error. Press Enter to start it again.

## Phone access

Follow and answer your tabs from your phone while Termwatch runs on your computer. Termwatch serves the page on `127.0.0.1` only. Your phone reaches it over HTTPS through your own server and an SSH tunnel, so no port on your computer is open to the internet.

```
phone ──HTTPS──▶ your server (Caddy or nginx) ──SSH tunnel──▶ Termwatch on 127.0.0.1:8765
```

1. In **Preferences → Phone access**, set a password of at least 12 characters and turn on **Web access**. Whoever knows the password can type into your Claude tabs, so make it long.
2. Give the tunnel its own SSH key, one that can do nothing but this forward. On your computer:

   ```sh
   ssh-keygen -t ed25519 -N "" -f ~/.ssh/termwatch_tunnel
   ssh -i ~/.ssh/termwatch_tunnel you@example.com exit   # once, to accept the server's host key
   ```

   On the server, add `~/.ssh/termwatch_tunnel.pub` to `~/.ssh/authorized_keys` with these options in front of it. They let the key open this one port and nothing else: no shell, no commands.

   ```
   command="/bin/false",restrict,port-forwarding,permitlisten="127.0.0.1:8765" ssh-ed25519 AAAA… you@computer
   ```

   Check that nothing on the server uses the port yet: `ss -ltn | grep 8765` should print nothing. If something does, pick another port in Preferences and use it everywhere below.

   So that the server notices a tunnel that died with your computer's sleep and frees its port within a minute and a half, add `/etc/ssh/sshd_config.d/keepalive.conf` on the server and reload SSH (`sudo sshd -t && sudo systemctl reload ssh`, or `sshd` outside Debian and Ubuntu):

   ```
   ClientAliveInterval 30
   ClientAliveCountMax 3
   ```

3. Keep the tunnel up with a systemd user service on your computer, `~/.config/systemd/user/termwatch-tunnel.service`:

   ```ini
   [Unit]
   Description=SSH tunnel for Termwatch's phone access

   [Service]
   ExecStart=/usr/bin/ssh -N -i %h/.ssh/termwatch_tunnel -o IdentitiesOnly=yes -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -R 127.0.0.1:8765:127.0.0.1:8765 you@example.com
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=default.target
   ```

   ```sh
   systemctl --user enable --now termwatch-tunnel
   ```

4. Serve it on a subdomain of yours. With Caddy, which gets the HTTPS certificate by itself:

   ```
   termwatch.example.com {
       reverse_proxy 127.0.0.1:8765
   }
   ```

   With nginx, add this server, then get a certificate with `sudo certbot --nginx -d termwatch.example.com`:

   ```nginx
   server {
       listen 80;
       server_name termwatch.example.com;
       location / {
           proxy_pass http://127.0.0.1:8765;
           proxy_set_header Host $host;
       }
   }
   ```

5. On an iPhone, open `https://termwatch.example.com` in Safari, tap **Share → Add to Home Screen**, then open Termwatch from the home screen and sign in there. The home screen app keeps its own sign-in, apart from Safari's.

- **Terminal** shows a tab as its terminal does, colors and cursor included, and changes as the tab does; while you scroll back to read, it holds still. It stays current when the tab isn't on screen and while your computer's screen is off. What you type there goes to the tab key by key, as on your computer: Tab completes, Backspace reaches text the tab already had, and the arrows move through Claude's menus and your shell's history. Tap the terminal to bring up the keyboard.
- **Chat** shows a Claude tab's or an agent's conversation from the transcript Claude Code writes. Claude's Markdown (headings, lists, tables, code) is laid out as on a web page, file edits show as red and green diffs, and a long tool result opens in full with a tap. Here you write a whole message, with your phone's autocorrect, and send it at once.
- **Changes** (in a git repo) lists the tab's uncommitted files; tap one for its diff. Swipe a file left to **Discard** its changes: back to the last commit, or deleted if it is new. **Commit** commits all of them with the message you type, hooks included.
- The photo button next to the message field sends Claude a photo or screenshot: the phone makes it smaller, Termwatch saves it in `~/.cache/termwatch/photos` (kept for a week) and puts its path in your message, as dropping a file on a tab does.
- In the list, swipe a tab left for **Mute** and **Close**, or right for **Allow** while it asks for permission. Hold a tab for **Rename**, **Copy Path**, **Mute** and **Close**. A muted tab sends no notifications.
- **Close tab** ends a tab's session, after you confirm. Termwatch keeps your last tab open, so the page keeps working.
- **New session** under the list starts Claude or a terminal on your computer: in the folder of an open tab or a recent conversation, or one you type. Claude starts in Auto permission mode unless you pick another, with your first message if you write one. Your computer keeps showing the tab it showed. Under it, **Resume a conversation** lists your recent Claude conversations that aren't open in a tab: tap one to pick it up.
- Allow and Deny answer only the permission request they came with. If anything else has happened in the conversation since, the page asks you to open the tab and answer there. While Claude asks for permission, the page doesn't send messages or typing, because their Enter would pick Yes.
- The keys under the conversation answer Claude's questions and menus: a number or the arrows and Enter pick an option, Esc interrupts, Shift+Tab switches the permission mode. Tab completes, ← and → move along the line, and ^C stops a command in a terminal (in Claude, twice quits it).
- **Theme** in **Settings**: Automatic follows your phone, or keep Termwatch Light, Light Blue, Dark or Dark Blue. Each phone keeps its own choice, apart from the computer's.
- Five wrong passwords in 15 minutes stop all sign-ins with a password for 15 minutes. Setting a new password signs every phone out and turns Face ID off.
- **Face ID**: in **Settings**, turn on **Sign in with Face ID**. The phone saves a passkey in iCloud Keychain, and from then on the sign-in page asks for Face ID by itself. If you cancel it, or it doesn't work, the password shows, with a button for Face ID again. Termwatch keeps only the passkey's public key; turning it off removes them all.
- **Notifications**: in the app's **Settings** (the gear), turn on **Allow Notifications** and allow them. Your computer then pushes one when Claude asks for something (a question, a permission request) or finishes, unless Termwatch is open on your phone, which shows it already. Tap one to open that tab; the app icon counts the tabs that need you. **Send test notification** checks the whole way. With **Only When I'm Away** (on unless you turn it off), a notification waits until your computer is locked or nobody has touched it for 2 minutes (on GNOME; elsewhere it goes right away), and goes only if the tab still needs you then. **Quiet Hours** hold them the same way until the hours end. **Usage Limits** tells you when a plan limit passes 90% and when it resets. When a tab's context passes 85% you get one notification (another only after it was compacted), its percentage turns orange in the list, and the tab shows a **Compact** button that sends `/compact` once Claude is done. On iPhone this works only in the app added to the Home Screen (iOS 16.4 or later). The push goes from your computer to Apple's (or Google's, or Mozilla's) push service, encrypted for your phone, so the service can't read it. It needs `python3-cryptography`, which Ubuntu installs by default.
- Your computer has to be awake.

## How it works

Termwatch is a single Python file on top of GTK 4, libadwaita and VTE.

```
claude (in a tab) ──hook──▶ termwatch --hook ──D-Bus──▶ Termwatch ──▶ tab status, notification, agent pane
```

- Each Claude tab is started as `claude --settings '<hooks>'`, through `termwatch --tee`: a small go-between that gives it a terminal of its own and copies what it prints to Termwatch, which keeps a screen of every tab for the phone. (VTE doesn't draw a tab you don't look at, nor anything while the screen is off.)
- The hooks call `termwatch --hook`, which forwards the event over D-Bus to the running app:
  - `UserPromptSubmit`, `Stop`, `StopFailure`, `Notification` and `PreToolUse` for `AskUserQuestion` drive the tab status and notifications.
  - `SessionStart` tracks the session folder.
  - `SubagentStart` and `SubagentStop` open and close agent panes.
  - `PermissionRequest` puts Allow / Deny on the notification. The hook itself never answers, so the terminal dialog works as usual. A button presses `1` or `Esc` in the tab only if three things hold: the notification's one-time token is still valid (it expires as soon as you look at the tab or the conversation moves on), the permission dialog is on screen, and it shows the same command or file. Otherwise the button just opens the tab.
- The status line command (`termwatch --statusline`) passes the model, context use, cost and usage limits to the app, then runs your own status line from your settings and prints its output, so it looks the same as before.
- The account and plan in the header bar come from Claude Code's own `~/.claude.json`, which Termwatch only reads.
- Agent panes follow the transcript that Claude Code writes for every subagent (`~/.claude/projects/…/subagents/agent-<id>.jsonl`).
- Your `~/.claude/settings.json` is never modified.

State (tabs, grid, font, theme, sound) lives in `~/.config/termwatch/state.json`. Phone access settings, the password's scrypt hash, the passkeys' public keys, the key that signs notifications and the phones that take them live in `~/.config/termwatch/remote.json`, readable only by you.

## FAQ

**Does anything get sent anywhere?**
No. Each tab runs the official `claude` CLI, and Termwatch only listens to its hook events over local D-Bus and reads the transcripts Claude Code already writes on your machine. Your name, email and plan, shown in the header bar, are read from `~/.claude.json` and stay there. [Phone access](#phone-access) is off until you turn it on, and even then Termwatch listens on `127.0.0.1` only: the page leaves your computer only through a tunnel you set up yourself. Phone notifications, if you turn them on, go through your phone's push service (Apple's, Google's or Mozilla's), encrypted so that it can't read them.

**Does it change my Claude Code settings?**
No. The hooks and the status line are passed to each session it starts with `--settings`. Your `~/.claude/settings.json` is never touched, and your own status line still shows: Termwatch runs it for you.

**Why the new name?**
It was called Claude View until 0.5.0. Anthropic doesn't allow its product names in the names of other products, so it is Termwatch now. Installing the 0.5.0 package replaces the old one, and your tabs carry over.

**API key, Bedrock or Vertex?**
Whatever your `claude` is set up to use. It is the same CLI.

**Can I keep using `claude` in my normal terminal?**
Yes. Only the sessions Termwatch starts get its hooks.

**macOS or Windows?**
No. It is built on GTK 4, VTE and D-Bus, and runs on Linux desktops (X11 or Wayland).

**Which Claude Code version?**
A recent one. 0.7.0 is tested with Claude Code 2.1.353. Panes, notifications and meters rely on hooks such as `SubagentStart`, `StopFailure` and `PermissionRequest`, so update `claude` if one of them doesn't show up.

## Contributing

Bug reports, ideas and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run it from source and how the single file is laid out.

```sh
./termwatch              # run from source
python3 smoke_test.py    # walks through tabs, grid, hooks, agent panes and state (needs a desktop session)
./build-deb.sh           # builds dist/termwatch_<version>_all.deb
```

Pushing a `v*` tag builds the `.deb` and publishes a GitHub release.

## Roadmap

- Flatpak and AppImage packages
- Sessions that keep running when the window closes (`claude --bg`)
- Translations


## License

[MIT](LICENSE)

Termwatch is an independent project. It is not affiliated with or endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.
