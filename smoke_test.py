#!/usr/bin/env python3
"""Smoke test: starts Termwatch with 3 shell tabs and a throwaway config, then walks through the features.
Needs a graphical session. Run: python3 smoke_test.py"""
import json
import os
import sys
import tempfile
import time
import traceback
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


def check():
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
    w.close_tab(sh)

    w.search.set_text("x")
    w.find(None)
    w.find(False)
    w.set_theme("dark")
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
