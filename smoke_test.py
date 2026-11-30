#!/usr/bin/env python3
"""Smoke test: starts Claude View with 3 shell tabs and a throwaway config, then walks through the features.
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
cfg = tempfile.mkdtemp()
os.environ["XDG_CONFIG_HOME"] = cfg  # before GLib is imported, so the real config is untouched
os.makedirs(os.path.join(cfg, "claude-view"))
with open(os.path.join(cfg, "claude-view", "state.json"), "w") as f:
    json.dump({"sound": False, "tabs": [{"cwd": ROOT, "kind": "shell"}, {"cwd": "/tmp", "kind": "shell"},
                                        {"cwd": os.path.expanduser("~"), "kind": "shell"}]}, f)

loader = SourceFileLoader("cv", os.path.join(ROOT, "claude-view"))
cv = module_from_spec(spec_from_loader("cv", loader))
loader.exec_module(cv)
GLib, Pango = cv.GLib, cv.Pango

app = cv.App()
app.set_application_id(cv.APP_ID + ".SmokeTest")  # doesn't clash with the real app if it is running
result = {}


def term_text(term, needle):
    """VTE processes fed output with a short delay; wait up to 2 s for the needle to show up."""
    end = time.monotonic() + 2
    while needle not in term.get_text_format(cv.Vte.Format.TEXT) and time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)
    return term.get_text_format(cv.Vte.Format.TEXT)


def wait(cond):
    end = time.monotonic() + 3
    while not cond() and time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)
    return cond()


def check():
    w = app.win
    assert not w.tabs and w.stack.get_visible_child_name() == "start" and len(w.offer) == 3
    w.restore()  # the start page's "Restore 3 Tabs"
    assert w.stack.get_visible_child_name() == "tabs" and not w.offer
    a, b, c = w.tabs
    assert wait(lambda: a.branch), "git branch was not read"

    c.row.activate_action("tab.pin", None)
    assert w.tabs[0] is c and c.pinned, "pinned tab is not on top"
    a.row.activate_action("tab.color", GLib.Variant("s", "red"))
    assert a.color == "red"
    w.move_tab(a.id, b)  # a moves after b
    assert w.tabs == [c, b, a], [t.id for t in w.tabs]

    w.set_grid(True)
    b.grid_check.set_active(False)
    assert w.shown == 2, w.shown  # b is excluded from the grid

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
    a.set_attn(False)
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

    w.search.set_text("x")
    w.find(None)
    w.find(False)
    w.set_theme("dark")
    w.set_font(Pango.FontDescription.from_string("Monospace 12"))
    w.close_tab(b)
    assert b not in w.tabs

    w.save()
    with open(cv.STATE) as f:
        st = json.load(f)
    assert [t["pinned"] for t in st["tabs"]] == [True, False]
    assert st["tabs"][1]["color"] == "red" and st["tabs"][1]["session"] == "s1"
    assert st["theme"] == "dark" and st["font"] == "Monospace 12" and not st["grid"]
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
