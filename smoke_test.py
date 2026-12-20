#!/usr/bin/env python3
"""Smoke test: starts Termwatch with 3 shell tabs and a throwaway config, then walks through the features.
Needs a graphical session. Run: python3 smoke_test.py"""
import base64
import gzip
import hashlib
import io
import json
import os
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader

ROOT = os.path.dirname(os.path.abspath(__file__))
fake = tempfile.mkdtemp()  # a claude that fails like a resume of a deleted conversation
with open(os.path.join(fake, "claude"), "w") as f:
    f.write('#!/bin/sh\necho "No conversation found with session ID: gone"\nexit 1\n')
os.chmod(os.path.join(fake, "claude"), 0o755)
os.environ["PATH"] = fake + ":" + os.environ["PATH"]
os.environ["SHELL"] = "/bin/sh"  # not your shell: a prompt that redraws itself on resize garbles what the test types in
cfg = tempfile.mkdtemp()
os.environ["CLAUDE_CONFIG_DIR"] = cfg  # a made-up account, not yours
with open(os.path.join(cfg, ".claude.json"), "w") as f:
    json.dump({"oauthAccount": {"displayName": "Ada", "emailAddress": "ada@example.com", "organizationType": "claude_max",
                                "userRateLimitTier": "default_claude_max_20x", "billingType": "stripe_subscription"}}, f)
os.environ["XDG_CONFIG_HOME"] = cfg  # before GLib is imported, so the real config is untouched
os.environ["XDG_CACHE_HOME"] = os.path.join(cfg, "cache")  # pictures from the phone too
os.makedirs(os.path.join(cfg, "claude-view"))  # saved by Claude View, as before the rename: Termwatch must pick it up
with open(os.path.join(cfg, "claude-view", "state.json"), "w") as f:
    json.dump({"sound": False, "tabs": [{"cwd": ROOT, "kind": "shell"}, {"cwd": "/tmp", "kind": "shell"},
                                        {"cwd": os.path.expanduser("~"), "kind": "shell"}]}, f)

loader = SourceFileLoader("cv", os.path.join(ROOT, "termwatch"))
cv = module_from_spec(spec_from_loader("cv", loader))
loader.exec_module(cv)
GLib, Pango = cv.GLib, cv.Pango

app = cv.App()
app.set_application_id(cv.APP_ID + ".SmokeTest")  # doesn't clash with the real app if it is running
result = {}


def term_text(term, needle):
    """VTE processes fed output with a short delay; wait up to 2 s for the needle to show up."""
    wait(lambda: needle in term.get_text_format(cv.Vte.Format.TEXT), 2)
    return term.get_text_format(cv.Vte.Format.TEXT)


def wait(cond, secs=3):
    """Run the main loop the way the app does, blocking until something is due. (Polling it between sleeps
    finds a frame due every time while a spinner turns, and the terminals not shown never get their turn.)"""
    end = time.monotonic() + secs
    tick = GLib.timeout_add(10, lambda: True, priority=GLib.PRIORITY_LOW)  # wakes the loop to check the time
    while not cond() and time.monotonic() < end:
        GLib.MainContext.default().iteration(True)
    GLib.source_remove(tick)
    return cond()


def descendants(w):
    c = w.get_first_child()
    while c:
        yield c
        yield from descendants(c)
        c = c.get_next_sibling()


def check_screen():
    """The phone's terminal: what Claude Code and shells print, as the phone gets it."""
    def text(vt):
        return ["".join(t for t, _ in line) for line in vt.snapshot(100)[0]]
    vt = cv.Screen(2, 10)
    vt.feed(b"$ ls\x1b[D")  # the cursor: a block on its cell, the colors swapped
    assert vt.snapshot(1)[0][0] == [("$ l", cv.PLAIN), ("s", (None, None, cv.INVERSE))], vt.snapshot(1)
    vt.feed(b"\x1b[?25l")  # hidden, as Claude Code does
    assert vt.snapshot(1)[0][0] == [("$ ls", cv.PLAIN)]
    vt = cv.Screen(5, 20)
    vt.feed(b"\x1b[?25lhello \x1b[31mred\x1b[0m\r\nline2")
    assert vt.snapshot(10)[0][0][1] == ("red", (1, None, 0))
    vt.feed(b"\r\n\x1b[2K\x1b[1A\x1b[2K\x1b[G> typing\x1b[K")  # how Claude Code redraws its prompt
    assert text(vt) == ["hello red", "> typing"], text(vt)
    vt.feed(b"\r\n" + b"\r\n".join(b"l%d" % i for i in range(10)))
    assert text(vt)[-1] == "l9" and text(vt)[0] == "hello red" and len(vt.lines) >= 3  # the scrollback
    vt.feed(b"\r\n\x1b[3")
    vt.feed(b"2m\xc5")  # a sequence and a character cut between two reads
    vt.feed(b"\xbe\x1b[0m")
    assert text(vt)[-1] == "ž" and vt.snapshot(1)[0][0][0][1][0] == 2, text(vt)
    vt = cv.Screen(3, 10)
    vt.feed("\x1b[?25lab好cd\r\n".encode() + b"0123456789AB")  # wide characters; a wrapped line, one line again for the phone
    assert text(vt) == ["ab好cd", "0123456789AB"] and vt.screen[1][2], text(vt)
    vt.feed(b"\x1b[?1049h\x1b[Hvim\x1b[?1049l\x1b]termwatch;size;4;30\x07")  # full-screen programs, a resize
    assert text(vt)[-1] == "AB" and (vt.rows, vt.cols) == (4, 30), text(vt)
    vt = cv.Screen(2, 20)
    vt.feed(b"\x1b[?25l\x1b[38;2;255;0;0mR\x1b[48;5;196mB\x1b[0;7mI")
    assert cv.css_runs(vt.snapshot(1)[0][0], "dark") == [["R", "#ff0000", None, 0], ["B", "#ff0000", "#ff0000", 0],
                                                          ["I", "#191918", "#ECEAE3", 0]]


def check():
    check_screen()
    w = app.win
    assert not w.tabs and w.stack.get_visible_child_name() == "start" and len(w.offer) == 3
    w.restore()  # the start page's "Restore 3 Tabs"
    assert w.stack.get_visible_child_name() == "tabs" and not w.offer
    a, b, c = w.tabs
    assert wait(lambda: a.branch), "git branch was not read"
    assert a.spawned and not b.spawned and not c.spawned  # restored tabs start when they are first shown

    c.row.activate_action("tab.pin", None)
    assert w.tabs[0] is c and c.pinned, "pinned tab is not on top"
    a.row.activate_action("tab.color", GLib.Variant("s", "red"))
    assert a.color == "red"
    w.move_tab(a.id, b)  # a moves after b
    assert w.tabs == [c, b, a], [t.id for t in w.tabs]

    w.set_grid(True)
    b.grid_check.set_active(False)
    assert w.shown == 2, w.shown  # b is excluded from the grid
    p = w.tiles.get_child()  # drag the gap between tiles to resize them
    assert isinstance(p, cv.Gtk.Paned) and wait(lambda: p.props.position_set)
    assert abs(p.get_position() - p.get_width() / 2) < 10, (p.get_position(), p.get_width())  # equal halves
    p.set_position(150)
    w.select(a)
    assert w.tiles.get_child() is p and p.get_position() == 150  # clicking another tile keeps your sizes
    b.grid_check.set_active(True)
    w.move_tab(a.id, b)  # a's title dragged onto b
    top = w.tiles.get_child().get_start_child()  # 3 tiles: c a on top, b below
    assert w.tabs == [c, a, b] and top.get_start_child() is c.box and top.get_end_child() is a.box
    assert w.get_focus() is a.term  # moving the terminal into a new pane keeps you typing in it
    w.move_tab(a.id, b)
    b.grid_check.set_active(False)

    w.select(c)
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    assert a.busy and a.session == "s1"
    w.on_hook({"tab": a.id, "event": "Stop"})
    assert not a.busy and a.attn and w.badge == 1
    w.select(a)
    assert not a.attn and w.badge == 0

    # Subagent: a fake transcript in the same format Claude Code writes.
    tdir = tempfile.mkdtemp()
    os.makedirs(os.path.join(tdir, "sess", "subagents"))
    ap = os.path.join(tdir, "sess", "subagents", "agent-x1.jsonl")
    with open(ap.removesuffix(".jsonl") + ".meta.json", "w") as f:
        json.dump({"description": "Count lines"}, f)
    with open(ap, "w") as f:
        for d in ({"type": "user", "message": {"content": "Count the lines"}},
                  {"type": "assistant", "message": {"content": [
                      {"type": "tool_use", "name": "Bash", "input": {"command": "wc -l one.txt"}}]}},
                  {"type": "user", "message": {"content": [{"type": "tool_result", "content": "2 one.txt"}]}},
                  {"type": "user", "message": {"content": "[handback-send-enforce] internal nudge"}},
                  {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "h1", "name": "SubagentHandback",
                                                                  "input": {"message": "one.txt has 2 lines"}}]}},
                  {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "h1",
                                                            "content": '{"success":true}'}]}}):
            f.write(json.dumps(d) + "\n")
    w.set_grid(False)
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    w.on_hook({"tab": a.id, "event": "SubagentStart", "agent": "x1", "agent_type": "general-purpose",
               "transcript": os.path.join(tdir, "sess.jsonl")})
    ag = a.agents[0]
    ag.tail()
    txt = term_text(ag.term, "one.txt has 2 lines")
    assert '"success"' not in txt and "nudge" not in txt, txt  # internal noise is hidden
    assert "● Bash wc -l one.txt" in txt and "one.txt has 2 lines" in txt and ag.name == "Count lines", \
        (ag.tail_pos, ag.name, txt)
    assert w.shown == 2  # main tab and agent side by side
    w.on_hook({"tab": a.id, "event": "SubagentStart", "agent": "x1", "transcript": os.path.join(tdir, "sess.jsonl")})
    assert len(a.agents) == 1  # the same agent again reuses its pane
    w.on_hook({"tab": a.id, "event": "Stop", "bg": 1})
    assert a.busy  # agent still running, so no "finished"
    w.on_hook({"tab": a.id, "event": "SubagentStop", "agent": "x1", "agent_transcript": ap})
    txt = term_text(ag.term, "Done")
    assert ag.done and "Done" in txt, (ag.done, txt)
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1", "auto": True})
    assert a.agents  # the agent result Claude receives back doesn't clear the view
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    assert a.agents  # agent finished seconds ago: probably its result, keep the view
    ag.done_at -= 60
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    assert not a.agents and w.shown == 1  # a real new message clears finished agents

    # Informational notifications stay quiet; idle and API errors clear the spinner.
    w.select(c)
    a.set_attn("")
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    w.on_hook({"tab": a.id, "event": "Notification", "kind": "agent_completed", "text": "x finished"})
    assert a.busy and not a.attn
    w.on_hook({"tab": a.id, "event": "Notification", "kind": "idle_prompt"})
    assert not a.busy and not a.attn
    w.on_hook({"tab": a.id, "event": "UserPromptSubmit", "session": "s1"})
    w.on_hook({"tab": a.id, "event": "StopFailure", "text": "rate limit"})
    assert not a.busy and a.attn

    # claude fails to resume: the tab stays with its error, Enter starts a new conversation.
    d = w.add_tab(ROOT, session="gone", name="Keep me")
    assert wait(lambda: d.dead), "tab with a failed claude was not kept"
    assert d in w.tabs and d.session is None and "can't be resumed" in term_text(d.term, "resumed")
    d.on_key(None, cv.Gdk.KEY_Return, 0, 0)
    assert wait(lambda: d.dead) and "exited with code 1" in term_text(d.term, "code 1")
    w.close_tab(d)

    # Two attention levels, "next waiting" (blocked first), at most 3 agents next to the main tab.
    w.select(c)
    w.on_hook({"tab": a.id, "event": "Stop", "text": "All done"})
    w.on_hook({"tab": b.id, "event": "PreToolUse", "text": "Which one?"})
    assert a.attn == "done" and b.attn == "ask" and w.badge == 2, (a.attn, b.attn, w.badge)
    w.next_waiting()
    assert w.current is b and not b.attn
    w.next_waiting()
    assert w.current is a
    for i in range(5):
        w.on_hook({"tab": a.id, "event": "SubagentStart", "agent": f"y{i}", "transcript": os.path.join(tdir, "s2.jsonl")})
    assert w.shown == 4 and not a.agents[0].in_grid, w.shown
    w.cycle(1)
    assert w.current is not None and not w.current.agent  # cycling skips agent panes
    w.grid_btn.grab_focus()  # as a click on it does: the keyboard goes back to the terminal
    assert wait(lambda: w.get_focus() is w.current.term), w.get_focus()
    w.switcher()
    assert w.get_visible_dialog()
    w.get_visible_dialog().close()
    a.show_changes()  # git diff of the repo this test lives in
    assert wait(lambda: a.changes.term.get_text_format(cv.Vte.Format.TEXT).strip())
    a.changes.close()
    assert a.changes is None

    # Context meter and usage limits (from the statusLine), Allow from a notification, the New Session dialog.
    w.on_hook({"tab": a.id, "event": "Status", "ctx": 42.4, "size": 1000000, "cost": 1.5, "model": "Opus 4.5",
               "limits": {"five_hour": {"used_percentage": 85, "resets_at": time.time() + 3600 + 930}}})
    box, bar, pct = w.gauges["five_hour"]
    assert a.meter.get_label() == "42%" and pct.get_label() == "85%" and bar.has_css_class("warning")
    assert "resets in 1h 15m" in box.get_tooltip_text() and not w.gauges["seven_day"][0].get_visible()
    theme = cv.Gtk.CssProvider()  # a GTK theme in ~/.config/gtk-4.0 that styles level bars must not reach ours
    theme.load_from_string("levelbar block { min-width: 32px; }")
    display = cv.Gdk.Display.get_default()
    cv.Gtk.StyleContext.add_provider_for_display(display, theme, cv.Gtk.STYLE_PROVIDER_PRIORITY_USER)
    bar.set_value(0.05)
    filled = bar.get_first_child().get_first_child()  # the trough's filled block
    wait(lambda: False, 0.5)  # restyled and laid out
    assert filled.has_css_class("filled") and filled.get_mapped() and filled.get_width() < 32, filled.get_width()
    cv.Gtk.StyleContext.remove_provider_for_display(display, theme)
    w.select(a)
    assert w.chip.get_label() == "Opus 4.5" and w.chip.has_css_class("m-opus") and w.cost.get_label() == "$1.50"
    assert cv.plan(cv.account()) == "Max · 20x" and cv.limit({"used_percentage": 50, "resets_at": 1}) == (0, 1)
    w.stats.popup()  # the details: account, model, limits, cost
    page = w.stats.get_popover().get_child()
    labels = [l.get_label() for l in descendants(page) if isinstance(l, cv.Gtk.Label)]
    assert "ada@example.com" in labels and "Max · 20x" in labels and "$1.50" in labels, labels
    w.stats.popdown()
    w.on_hook({"tab": c.id, "event": "PermissionRequest", "tool": "Bash", "input": {"command": "rm -rf dist"}})
    assert c.attn == "ask"
    c.term.feed("Bash command\r\n  rm -rf dist\r\nDo you want to proceed?\r\n❯ 1. Yes\r\n  2. No\r\n"
                "Esc to cancel · Tab to amend\r\n".encode())
    term_text(c.term, "Esc to cancel")
    token = c.perm
    w.permit(c.id, "old-token", "allow")
    assert w.current is c and not c.perm  # an older notification: no answer, the tab is shown instead
    w.select(a)
    w.on_hook({"tab": c.id, "event": "PermissionRequest", "tool": "Bash", "input": {"command": "rm -rf dist"}})
    assert c.perm and c.perm != token and c.perm_key == "rm-rfdist"
    w.permit(c.id, c.perm, "allow")
    assert not c.attn and not c.perm and w.current is a  # answered in place, without switching tabs
    w.new_session()
    assert w.get_visible_dialog()
    w.get_visible_dialog().close()
    sh = w.add_tab(ROOT, "shell")
    sh.pending = b"echo pending-$((40 + 2))\n"  # how "Open Pull Request" types its command once the shell is up
    assert wait(lambda: "pending-42" in sh.term.get_text_format(cv.Vte.Format.TEXT), 10), \
        "pending input was lost (a blanked screen also stalls the terminals)"
    # The tab's program has a pty of its own (termwatch --tee): with the tab's terminal settings, signals as usual,
    # and the tab closes when the shell exits, even if a job it started still runs.
    sh.term.feed_child(b"stty -a | grep -o -- '-*iutf8'; yes | head -1; echo piped-$?\n")
    assert wait(lambda: "piped-0" in sh.term.get_text_format(cv.Vte.Format.TEXT), 10)
    out = sh.term.get_text_format(cv.Vte.Format.TEXT)
    assert "Broken pipe" not in out and "\niutf8" in out, out
    sh.term.feed_child(b"sleep 5 & exit\n")
    assert wait(lambda: sh not in w.tabs, 10), "the shell exited, its tab stayed"

    # Phone access: the page, the password, the tab list, typing into a tab, its screen, Allow, the lockout.
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        port = so.getsockname()[1]
    assert w.remote.set(on=True, port=port) is None and not w.remote.server  # no password yet: stays off
    assert w.remote.set_password("correct horse battery") is None and w.remote.server
    assert os.stat(cv.REMOTE).st_mode & 0o777 == 0o600

    def http(path, body=None, cookie="", ctype="application/json", extra=None):
        out = {}

        def go():
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}",
                                         headers={"Content-Type": ctype, "Cookie": cookie, **(extra or {})},
                                         data=None if body is None else json.dumps(body).encode())
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    out["r"] = r.status, r.headers, r.read()
            except urllib.error.HTTPError as e:
                out["r"] = e.code, e.headers, e.read()
        threading.Thread(target=go).start()  # the server answers through this main loop: don't block it
        assert wait(lambda: "r" in out, 8), path
        return out["r"]
    code, _, page = http("/")
    assert code == 200 and b'rel="manifest"' in page and http("/icon.png")[0] == 200
    loader = cv.GdkPixbuf.PixbufLoader()  # the desktop icon, without its margin and corners
    loader.write(http("/icon.png")[2])
    loader.close()
    icon = loader.get_pixbuf()
    assert icon.get_width() == 180 and icon.get_pixels()[3] == 255  # square: iOS rounds it, and see-through goes black
    assert http("/favicon.png")[2][:8] == b"\x89PNG\r\n\x1a\n"
    assert b'href="/icon.png?v=2"' in page and http("/icon.png?v=2")[2] == http("/icon.png")[2]
    code, headers, packed = http("/app.js", extra={"Accept-Encoding": "gzip, br"})  # smaller on mobile data
    assert headers["Content-Encoding"] == "gzip" and b"follow(" in gzip.decompress(packed)
    assert http("/api/state")[0] == 401 and http("/api/login", {"password": "wrong"})[0] == 401
    code, headers, _ = http("/api/login", {"password": "correct horse battery"})
    assert code == 200 and "HttpOnly" in headers["Set-Cookie"]
    me = headers["Set-Cookie"].split(";")[0]
    st = json.loads(http("/api/state", cookie=me)[2])
    assert [t["id"] for t in st["tabs"]] == [t.id for t in w.tabs] and st["limits"][0]["used"] == 85, st
    assert http("/api/send", {"tab": a.id, "text": "echo phone-$((6 * 7))"}, me)[0] == 200
    assert wait(lambda: "phone-42" in a.term.get_text_format(cv.Vte.Format.TEXT), 5), "the phone's message was not typed"
    def term(t, v=""):  # what the phone's Terminal view gets, as plain lines
        r = json.loads(http(f"/api/term?tab={t.id}&v={v}", cookie=me)[2])
        return r if r.get("same") else {**r, "text": ["".join(run[0] for run in line) for line in r["lines"]]}
    scr = term(a)
    assert any("phone-42" in ln for ln in scr["text"]) and scr["started"], scr
    assert term(a, scr["v"]) == {"same": True}
    # Typed straight into the terminal, a few keys at a time, as the phone's keyboard sends them.
    for keys in ("echo ty", "pex\x7fd-$((5 * 5))", "\r"):
        assert http("/api/send", {"tab": a.id, "text": keys, "raw": True}, me)[0] == 200
    assert wait(lambda: "typed-25" in a.term.get_text_format(cv.Vte.Format.TEXT), 5), "raw keys were not typed"
    assert http("/api/key", {"tab": a.id, "key": "left"}, me)[0] == 200
    # The Terminal's next look waits until the screen changes, and comes back as soon as it does.
    scr, start = term(a), time.monotonic()
    GLib.timeout_add(300, lambda: a.out(b"poke\r\n") and False)
    r = json.loads(http(f"/api/term?tab={a.id}&v={scr['v']}&wait=1", cookie=me)[2])
    assert r["v"] > scr["v"] and time.monotonic() - start < 3, r
    # A tab that isn't on screen isn't drawn by VTE; the phone still sees what it prints (tee() and Screen).
    hidden = w.add_tab(tdir, "shell", select=False)
    hidden.pending = b"printf 'hidden-%s \\033[32mgreen\\033[0m\\n' $((6 * 7))\n"
    assert wait(lambda: any("hidden-42 green" in ln for ln in term(hidden)["text"]), 8), term(hidden)
    runs = next(line for line in json.loads(http(f"/api/term?tab={hidden.id}", cookie=me)[2])["lines"]
                if "hidden-42" in "".join(r[0] for r in line) and len(line) > 1)
    assert runs[1][:2] == ["green", cv.PALETTES["dark"][2][2]], runs  # its colors too
    runs = next(line for line in json.loads(http(f"/api/term?tab={hidden.id}&scheme=light-blue", cookie=me)[2])["lines"]
                if "hidden-42" in "".join(r[0] for r in line) and len(line) > 1)
    assert runs[1][1] == cv.PALETTES["light-blue"][2][2]  # in the phone's theme
    assert http("/api/close", {"tab": hidden.id}, me)[0] == 200 and hidden not in w.tabs
    # A new session from the phone: in a folder you pick, next to the tab the computer shows.
    form = json.loads(http("/api/new", cookie=me)[2])
    assert cv.tilde(a.dir) in form["folders"] and ["auto", "Auto"] in form["modes"], form
    shown, n = w.current, len(w.tabs)
    code, _, out = http("/api/open", {"kind": "claude", "dir": tdir, "mode": "auto", "text": " -fix it "}, me)
    new = w.tabs[-1]
    assert code == 200 and json.loads(out)["tab"] == new.id and len(w.tabs) == n + 1 and w.current is shown
    assert new.flags == ["--permission-mode", "auto"] and new.args == ["--", "-fix it"], (new.flags, new.args)
    assert http("/api/open", {"kind": "claude", "dir": tdir, "mode": "yolo"}, me)[0] == 400
    assert http("/api/open", {"kind": "shell", "dir": "~/no/such/folder"}, me)[0] == 409 and len(w.tabs) == n + 1
    w.close_tab(new)
    # A recent conversation, resumed from the phone: in a new tab, then in the tab it is open in.
    os.makedirs(os.path.join(cfg, "projects", "p"), exist_ok=True)
    with open(os.path.join(cfg, "projects", "p", "old-talk.jsonl"), "w") as f:
        f.write(json.dumps({"cwd": tdir, "aiTitle": "Fix the login page"}) + "\n")
    form = json.loads(http("/api/new", cookie=me)[2])
    assert {"id": "old-talk", "title": "Fix the login page", "dir": cv.tilde(tdir), "ago": "just now"} in form["sessions"]
    assert http("/api/resume", {"session": "made-up"}, me)[0] == 409 and len(w.tabs) == n
    code, _, out = http("/api/resume", {"session": "old-talk"}, me)
    old = w.tabs[-1]
    assert code == 200 and json.loads(out)["tab"] == old.id and old.session == "old-talk" and w.current is shown
    old.session = "old-talk"  # the claude this test runs can't resume it, and forgets it
    assert json.loads(http("/api/resume", {"session": "old-talk"}, me)[2])["tab"] == old.id and len(w.tabs) == n + 1
    assert "old-talk" not in [x["id"] for x in json.loads(http("/api/new", cookie=me)[2])["sessions"]]
    w.close_tab(old)
    tp = os.path.join(tdir, "conv.jsonl")  # what the phone shows of a Claude tab: its transcript
    with open(tp, "w") as f:
        for d in ({"type": "user", "message": {"content": "fix the login"}},
                  {"type": "user", "isMeta": True, "message": {"content": [{"type": "text", "text": "meta"}]}},
                  {"type": "user", "message": {"content": "<command-name>/model</command-name>"}},
                  {"type": "assistant", "message": {"content": [{"type": "thinking", "thinking": "hm"},
                                                                {"type": "text", "text": "Looking."},
                                                                {"type": "tool_use", "name": "Read", "input": {"file_path": "/a/b.ts"}}]}},
                  {"type": "user", "message": {"content": [{"type": "tool_result", "content": "1\n2\n3\n4\n5\n6\n7\n8"}]}},
                  {"type": "user", "toolUseResult": {"structuredPatch": [{"oldStart": 3, "oldLines": 1, "newStart": 3,
                                                                          "newLines": 1, "lines": ["-a", "+b"]}]},
                   "message": {"content": [{"type": "tool_result", "content": "The file was updated."}]}}):
            f.write(json.dumps(d) + "\n")
    w.on_hook({"tab": a.id, "event": "SessionStart", "transcript": tp})
    log = json.loads(http(f"/api/log?tab={a.id}", cookie=me)[2])
    assert log["items"] == [["you", "fix the login", ""], ["claude", "Looking.", ""], ["tool", "Read", "/a/b.ts"],
                            ["out", "1\n2\n3\n4\n5\n6\n7\n8", ""], ["diff", "@@ -3,1 +3,1 @@\n-a\n+b", ""]], log
    assert json.loads(http(f"/api/log?tab={a.id}&size={log['size']}", cookie=me)[2]) == {"same": True}
    assert json.loads(http(f"/api/log?tab={a.agents[0].id}", cookie=me)[2])["items"] == []  # agents too, once written
    w.on_hook({"tab": c.id, "event": "PreToolUse", "text": "Which database?", "options": ["Postgres", "SQLite"]})
    assert c.note == "Question: Which database?\n1. Postgres\n2. SQLite", c.note
    st = json.loads(http("/api/state", cookie=me)[2])
    assert [(t["status"], t["note"]) for t in st["tabs"] if t["id"] == c.id] == [("ask", c.note)], st
    assert http("/api/key", {"tab": a.id, "key": "rm -rf ~"}, me)[0] == 400  # only the keys on the page
    assert http("/api/key", {"tab": a.id, "key": "esc"}, me, "text/plain")[0] == 415  # a form on another site can't
    # Allow from the phone needs only the token: a tab that isn't shown (or a blanked screen) isn't redrawn.
    w.on_hook({"tab": c.id, "event": "PermissionRequest", "tool": "Bash", "input": {"command": "rm -rf build"}})
    assert http("/api/permit", {"tab": c.id, "token": "old", "answer": "allow"}, me)[0] == 409
    assert http("/api/permit", {"tab": c.id, "token": c.perm, "answer": "allow"}, me)[0] == 409  # not on screen yet
    w.on_hook({"tab": c.id, "event": "PermissionRequest", "tool": "Bash", "input": {"command": "rm -rf build"}})
    c.out("Bash command\r\n  rm -rf build\r\nDo you want to proceed?\r\n❯ 1. Yes\r\n  2. No\r\n"
          "Esc to cancel · Tab to amend\r\n".encode())  # what the phone checks: Termwatch's own copy of the screen
    assert http("/api/permit", {"tab": c.id, "token": c.perm, "answer": "allow"}, me)[0] == 200 and not c.perm
    a.perm = "pending"  # a message's Enter would pick the dialog's first option, Yes
    assert http("/api/send", {"tab": a.id, "text": "hi"}, me)[0] == 409 and a.perm
    assert http("/api/send", {"tab": a.id, "text": "1", "raw": True}, me)[0] == 409 and a.perm
    a.on_key(None, cv.Gdk.KEY_Shift_L, 0, 0)  # Shift alone (or a shortcut) reaches nothing: no answer
    assert a.perm == "pending"
    a.term.emit("commit", "a", 1)  # a key reached the tab: answered at the computer, the phone's buttons go
    assert not a.perm and not a.need

    # A tab's menu on the phone: Rename, Mute. A picture for Claude. The settings that live on the computer.
    assert http("/api/rename", {"tab": c.id, "name": "  db   work "}, me)[0] == 200 and c.name == "db work"
    assert http("/api/rename", {"tab": c.id, "name": ""}, me)[0] == 200 and c.name == ""  # the automatic name again
    assert http("/api/rename", {"tab": "gone", "name": "x"}, me)[0] == 404
    assert http("/api/mute", {"tab": c.id, "on": "yes"}, me)[0] == 400
    assert http("/api/mute", {"tab": c.id, "on": True}, me)[0] == 200 and c.muted
    assert [t["muted"] for t in json.loads(http("/api/state", cookie=me)[2])["tabs"] if t["id"] == c.id] == [True]
    png = b"\x89PNG\r\n\x1a\n" + os.urandom(64)
    assert http("/api/upload", {"data": base64.b64encode(png).decode()})[0] == 401
    code, _, out = http("/api/upload", {"data": base64.b64encode(png).decode()}, me)
    shot = shlex.split(json.loads(out)["path"])[0]
    with open(shot, "rb") as f:
        assert code == 200 and f.read() == png and os.stat(shot).st_mode & 0o777 == 0o600, out
    assert http("/api/upload", {"data": base64.b64encode(b"<script>").decode()}, me)[0] == 400  # pictures only
    prefs = json.loads(http("/api/settings", cookie=me)[2])
    assert prefs["away"] and prefs["limits"] and not prefs["quiet"]["on"] and not prefs["faceid"], prefs
    assert http("/api/settings", {"away": "no"}, me)[0] == 400
    assert http("/api/settings", {"quiet": {"on": True, "from": "24:00", "to": "08:00"}}, me)[0] == 400
    hhmm = [time.strftime("%H:%M", time.localtime(time.time() + d)) for d in (-60, 120)]  # past midnight works too
    assert http("/api/settings", {"away": False, "quiet": {"on": True, "from": hhmm[0], "to": hhmm[1]}}, me)[0] == 200
    assert w.remote.cfg["away"] is False and w.remote.quiet()
    assert http("/api/settings", {"quiet": {"on": False, "from": hhmm[0], "to": hhmm[1]}}, me)[0] == 200
    assert not w.remote.quiet()

    # Changes on the phone: the files and their diffs, Discard (only what git lists), Commit.
    repo = tempfile.mkdtemp()

    def git(*args):
        return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout

    def write(name, text):
        with open(os.path.join(repo, name), "w") as f:
            f.write(text)
    git("init", "-q")
    git("config", "user.name", "Ada")
    git("config", "user.email", "ada@example.com")
    write("a.txt", "one\n")
    git("add", ".")
    git("commit", "-qm", "first")
    write("a.txt", "two\n")
    write("new.txt", "hi\n")
    write("big.log", "x" * (2 << 20))
    os.symlink("nowhere", os.path.join(repo, "dangling"))
    g = w.add_tab(repo, "shell", select=False)
    ch = json.loads(http(f"/api/changes?tab={g.id}", cookie=me)[2])
    files = {f["path"]: f for f in ch["files"]}
    assert ch["repo"] and files["a.txt"]["status"] == "M" and "-one\n+two" in files["a.txt"]["diff"], ch
    assert files["new.txt"]["status"] == "?" and files["new.txt"]["diff"].endswith("+hi"), files
    assert files["big.log"]["diff"] == "\u2026 too big to show here" and "dangling" in files
    for f in ("big.log", "dangling"):
        assert http("/api/discard", {"tab": g.id, "path": f}, me)[0] == 200 and not os.path.lexists(os.path.join(repo, f))
    assert http("/api/discard", {"tab": g.id, "path": "../a.txt"}, me)[0] == 409  # not a file git lists
    assert http("/api/discard", {"tab": g.id, "path": "new.txt"}, me)[0] == 200
    assert not os.path.exists(os.path.join(repo, "new.txt"))
    assert http("/api/discard", {"tab": g.id, "path": "a.txt"}, me)[0] == 200
    assert git("show", ":a.txt") == "one\n" and git("status", "--porcelain") == ""
    write("b.txt", "b\n")
    assert http("/api/commit", {"tab": g.id, "message": "  "}, me)[0] == 400
    assert http("/api/commit", {"tab": g.id, "message": "add b"}, me)[0] == 200
    assert json.loads(http(f"/api/changes?tab={g.id}", cookie=me)[2]) == {"repo": True, "files": []}
    assert git("log", "--format=%s").splitlines() == ["add b", "first"]
    assert json.loads(http(f"/api/changes?tab={b.id}", cookie=me)[2])["repo"] is False  # /tmp
    assert http("/api/commit", {"tab": b.id, "message": "x"}, me)[0] == 409
    w.close_tab(g)

    # Notifications: the phone subscribes; a push is encrypted for it and signed with our key; a dead one goes.
    if cv.ec:
        from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
        ec = cv.ec
        # RFC 8291's own example first: a mistake in the key derivation would cancel out in a round trip.
        rfc = ec.derive_private_key(int.from_bytes(cv.unb64u("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"), "big"),
                                    ec.SECP256R1())
        ua = cv.unb64u("BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4")
        secret = rfc.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua))
        keys = cv.push_keys(secret, cv.unb64u("BTBZMqHH6r4Tts7J_aSIgg"), ua, cv.point(rfc.public_key()),
                            cv.unb64u("DGv6ra1nlYgDCS1FRnbzlw"))
        assert [cv.b64u(k) for k in keys] == ["oIhVW04MRdy2XN9CiKLxTg", "4h_95klXJ5E_qnoN"]
        key = json.loads(http("/api/push", cookie=me)[2])["key"]
        phone, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        sub = {"endpoint": "https://push.example/s1", "keys": {"p256dh": cv.b64u(cv.point(phone.public_key())),
                                                                "auth": cv.b64u(auth)}}
        assert http("/api/push", {"sub": {**sub, "endpoint": "http://push.example/s1"}, "on": True}, me)[0] == 400
        assert http("/api/push", {"sub": sub, "on": True}, me)[0] == 200 and len(w.remote.cfg["subs"]) == 1
        sent, status = [], [201]

        def fake_push(req, timeout):  # the push service
            if not req.full_url.startswith("https://push.example/"):
                return real(req, timeout=timeout)  # the test's own requests to the page
            sent.append(req)
            if status[0] >= 400:
                raise urllib.error.HTTPError(req.full_url, status[0], "", {}, io.BytesIO(b'{"reason":"x"}'))
            return io.BytesIO(b"")
        real, cv.urllib.request.urlopen = cv.urllib.request.urlopen, fake_push
        try:
            def opened(req):  # what the phone reads
                body = req.data
                salt, theirs = body[:16], body[21:86]
                secret = phone.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), theirs))
                cek, nonce = cv.push_keys(secret, auth, cv.point(phone.public_key()), theirs, salt)
                return json.loads(cv.AESGCM(cek).decrypt(nonce, body[86:], None)[:-1])
            assert http("/api/push/test", {"endpoint": sub["endpoint"]}, me)[0] == 200
            req = sent[-1]
            head, claims, sig = req.headers["Authorization"].split("t=")[1].split(",")[0].split(".")
            assert opened(req)["title"] == "Termwatch"
            raw = cv.unb64u(sig)
            ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), cv.unb64u(key)).verify(
                encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
                f"{head}.{claims}".encode(), ec.ECDSA(cv.hashes.SHA256()))  # raises if the signature is wrong
            assert json.loads(cv.unb64u(claims))["aud"] == "https://push.example"
            w.remote.seen = time.monotonic()  # the page is open on the phone: it asks for the tab list every 1.5 s
            w.alert(a, "Allow Bash rm -rf build?")
            time.sleep(.3)
            assert len(sent) == 1  # it shows the question already: no push
            w.remote.seen = 0
            w.alert(a, "Allow Bash rm -rf build?")
            assert wait(lambda: len(sent) == 2) and sent[-1].headers["Urgency"] == "high"
            # Held back while you are at the computer, sent once you leave; dropped if the tab moved on meanwhile.
            here = [True]
            w.remote.cfg["away"], w.remote.away = True, lambda: not here[0]
            w.alert(a, "Question: Which one?")
            time.sleep(.3)
            assert len(sent) == 2 and a.id in w.remote.held
            here[0] = False
            w.remote.release()
            assert wait(lambda: len(sent) == 3) and not w.remote.held and opened(sent[-1])["body"] == "Question: Which one?"
            here[0] = True
            w.alert(a, "Allow Bash: ls?")
            a.term.emit("commit", "a", 1)  # answered at the computer
            here[0] = False
            w.remote.release()
            time.sleep(.3)
            assert len(sent) == 3 and not w.remote.held
            # Quiet hours hold it as well. A muted tab sends nothing.
            w.remote.cfg["quiet"] = {"on": True, "from": hhmm[0], "to": hhmm[1]}
            w.alert(a, "Finished and waiting for you.", "done")
            time.sleep(.3)
            assert len(sent) == 3 and a.id in w.remote.held
            w.remote.cfg["quiet"]["on"] = False
            w.remote.release()
            assert wait(lambda: len(sent) == 4)
            w.alert(c, "Allow Bash: rm?")
            time.sleep(.3)
            assert len(sent) == 4 and not w.remote.held
            # Plan limits: one when past 90% (once a window), one when it resets after that.
            w.usage = {"five_hour": {"used_percentage": 93, "resets_at": time.time() + 3600}}
            w.update_stats()
            assert wait(lambda: len(sent) == 5) and opened(sent[-1])["title"] == "5-hour limit", opened(sent[-1])
            assert opened(sent[-1])["body"].startswith("93% used, resets in ")
            w.update_stats()
            time.sleep(.3)
            assert len(sent) == 5
            w.usage = {"five_hour": {"used_percentage": 93, "resets_at": time.time() - 1}}  # it reset since
            w.update_stats()
            assert wait(lambda: len(sent) == 6) and opened(sent[-1])["body"] == "It reset: you have all of it again."
            # Context: one when a tab passes 85%, none while it stays there, one more once it was compacted.
            w.on_hook({"tab": a.id, "event": "Status", "ctx": 86.4})
            assert wait(lambda: len(sent) == 7) and opened(sent[-1])["tab"] == a.id
            assert opened(sent[-1])["body"] == "Context is 86% full. Open the tab to compact it."
            assert next(t for t in json.loads(http("/api/state", cookie=me)[2])["tabs"] if t["id"] == a.id)["full"]
            w.remote.seen = 0  # asking for the tab list is what the open page does
            w.on_hook({"tab": a.id, "event": "Status", "ctx": 91})
            time.sleep(.3)
            assert len(sent) == 7
            w.on_hook({"tab": a.id, "event": "Status", "ctx": 12})
            w.on_hook({"tab": a.id, "event": "Status", "ctx": 88})
            assert wait(lambda: len(sent) == 8) and a.full
            del w.remote.away
            w.remote.cfg["away"] = False
            status[0] = 410  # the phone unsubscribed
            assert http("/api/push/test", {"endpoint": sub["endpoint"]}, me)[0] == 409
            assert wait(lambda: not w.remote.cfg["subs"])
        finally:
            cv.urllib.request.urlopen = real
        a.need = ""

        # Face ID: a passkey made on the phone (signed in), then signing in with it, once per challenge.
        made, origin = json.loads(http("/api/passkey")[2]), "https://term.example"
        assert not made["on"] and made["challenge"]
        pk = ec.generate_private_key(ec.SECP256R1())
        spki = pk.public_key().public_bytes(cv.serialization.Encoding.DER,
                                            cv.serialization.PublicFormat.SubjectPublicKeyInfo)

        def client(kind, challenge):
            return json.dumps({"type": kind, "challenge": challenge, "origin": origin}).encode()
        add = {"id": cv.b64u(b"cred-1"), "key": cv.b64u(spki),
               "clientData": cv.b64u(client("webauthn.create", made["challenge"]))}
        assert http("/api/passkey/add", add)[0] == 401
        assert http("/api/passkey/add", add, me)[0] == 200 and json.loads(http("/api/settings", cookie=me)[2])["faceid"]
        assert http("/api/passkey/add", add, me)[0] == 409  # its challenge is used up

        def face(rp="term.example", flags=5, key=pk, challenge=None):
            challenge = challenge or json.loads(http("/api/passkey")[2])["challenge"]
            data = client("webauthn.get", challenge)
            authd = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + b"\0\0\0\0"
            sig = key.sign(authd + hashlib.sha256(data).digest(), ec.ECDSA(cv.hashes.SHA256()))
            return http("/api/passkey/login", {"id": add["id"], "clientData": cv.b64u(data), "authData": cv.b64u(authd),
                                               "sig": cv.b64u(sig)})
        assert json.loads(http("/api/passkey")[2])["on"]
        challenge = json.loads(http("/api/passkey")[2])["challenge"]
        code, headers, _ = face(challenge=challenge)
        assert code == 200 and headers["Set-Cookie"].split(";")[0] == me
        assert face(challenge=challenge)[0] == 401  # once
        assert face(challenge="made-up")[0] == 401
        assert face(key=ec.generate_private_key(ec.SECP256R1()))[0] == 401  # another key
        assert face(flags=1)[0] == 401  # no Face ID, only a tap
        assert face(rp="evil.example")[0] == 401  # signed for another site
        assert http("/api/passkey/off", {}, me)[0] == 200 and not json.loads(http("/api/passkey")[2])["on"]

    for _ in range(4):
        http("/api/login", {"password": "nope"})
    assert http("/api/login", {"password": "correct horse battery"})[0] == 429  # 5 wrong in 15 minutes
    w.remote.cfg["passkeys"] = [{"id": "x"}]
    w.remote.set_password("another long password")
    assert http("/api/state", cookie=me)[0] == 401 and not w.remote.cfg["passkeys"]  # signed out, Face ID off
    w.remote.set(on=False)
    assert not w.remote.server
    app.show_prefs()  # with its Phone access group
    assert isinstance(w.get_visible_dialog(), cv.Adw.PreferencesDialog)
    w.get_visible_dialog().close()

    w.search.set_text("x")
    w.find(None)
    w.find(False)
    w.set_theme("dark-blue")  # libadwaita's dark stylesheet in our colors, over any GTK theme; the terminals too
    assert cv.Adw.StyleManager.get_default().get_dark() and cv.palette(w.theme) is cv.PALETTES["dark-blue"]
    reset, base, colors = (p.to_string() for p in app.looks)
    assert "windowcontrols" in base and "rgb(16,27,45)" in colors and "inherit" in reset
    w.set_theme("dark")  # yours, GTK theme and all
    assert not any(p.to_string().strip() for p in app.looks)
    w.set_font(Pango.FontDescription.from_string("Monospace 12"))
    w.close_tab(b)
    assert b not in w.tabs

    a.flags = ["--effort", "high"]
    w.save()
    assert cv.STATE.endswith("/termwatch/state.json")  # saved under the new name from now on
    with open(cv.STATE) as f:
        st = json.load(f)
    assert [t["pinned"] for t in st["tabs"]] == [True, False]
    assert st["tabs"][1]["color"] == "red" and st["tabs"][1]["session"] == "s1"
    assert st["theme"] == "dark" and st["font"] == "Monospace 12" and not st["grid"]
    assert len(st["size"]) == 2 and isinstance(st["selected"], int) and st["tabs"][1]["flags"] == ["--effort", "high"]
    result["ok"] = True


def run():
    try:
        check()
    except Exception as e:
        result["err"] = e
        traceback.print_exc()
    app.win.destroy()  # no confirmation dialog, even when the test fails
    return False


app.connect("activate", lambda *_: GLib.timeout_add(2000, run))
app.run([])
print("OK" if result.get("ok") else f"FAIL: {result.get('err')!r}")
sys.exit(0 if result.get("ok") else 1)
