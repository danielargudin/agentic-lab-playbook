#!/usr/bin/env python3
"""Does a real Claude Code run this hook, hand its advice to the model, and still launch the agent?

    python claude_code_check.py [--claude PATH]

No account, no cost: a small server on 127.0.0.1 plays the model. It asks for one generic agent described as
"Fix the login test", and the check then looks for the advice in the next request that Claude Code sends. It runs twice,
the second time with the hook's folder gone. Then it asks which of the settings in FORMS Claude Code can read. Everything is in a temporary folder with its own settings; the key is a dummy.
Not part of the test suite, because it needs Claude Code. Exit codes: 0 as expected, 1 not, 2 no Claude Code.
"""
import argparse
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

import agent_roster

LAUNCH = {"subagent_type": "general-purpose", "description": "Fix the login test", "prompt": "Say AGENT-RAN."}


class Model(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = json.dumps(body.get("messages", []))
        self.server.seen.append(text)
        tools = {t.get("name") for t in body.get("tools", [])}
        if "START-CHECK" in text and "tool_result" not in text and "Agent" in tools:
            block, delta, stop = ({"type": "tool_use", "id": "toolu_check", "name": "Agent", "input": {}},
                                  {"type": "input_json_delta", "partial_json": json.dumps(LAUNCH)}, "tool_use")
        else:
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "AGENT-RAN"}, "end_turn"
        message = {"id": "msg_check", "type": "message", "role": "assistant", "model": body.get("model"), "content": [],
                   "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        events = [{"type": "message_start", "message": message}, {"type": "content_block_start", "index": 0, "content_block": block},
                  {"type": "content_block_delta", "index": 0, "delta": delta}, {"type": "content_block_stop", "index": 0},
                  {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 1}},
                  {"type": "message_stop"}]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for e in events:
            self.wfile.write(("event: %s\ndata: %s\n\n" % (e["type"], json.dumps(e))).encode())


# (settings after the name, listed with plain line endings, listed with Windows line endings), as 2.1.265 answered. `lint` has
# to refuse what the first column drops, and to note what only the second one drops.
FORMS = (
    ("description: Text", True, True),
    ("description: Text at 10:30, see http://x.y", True, True),
    ("description: Text # any", True, True),
    ("description: 'Text: any kind'", True, True),
    ('description: "say \\"hi\\" now" # note', True, True),
    ("description: 'don''t touch'", True, True),
    ("description: >\n  Text: any\n  more", True, True),
    ('description: "Fix\n  it"', True, True),
    ("description: Fix\n  it now", True, True),
    ("description: 2026-01-01", True, True),
    ("description: Text\ntools: [Read, Write]", True, True),
    ("description: Text\ntools:\n- Read", True, True),
    ("description: Text\ntools: [\n  Read,\n  Write\n]", True, True),
    ("description : Text\n# note: a: b", True, True),
    ("description: Text: any kind", True, False),
    ("description: Use this for reviews. Examples: <example>Context: user asks</example>", True, False),
    ("description: *all* text", True, False),
    ("description: @home text", True, False),
    ("description: `a` text", True, False),
    ("description: %a text", True, False),
    ("description: [draft] text", True, False),
    ("description: {x} text", True, False),
    ("description: Text\ntools: Read: x", True, False),
    ("description: 'don't' touch", False, False),
    ('description: "Fix it" and more', False, False),
    ('description: "say "hi" now"', False, False),
    ('description: "Fix it', False, False),
    ('description: "path C:\\Users"', False, False),
    ("description: Text any:", False, False),
    ("description: Text:\tany", False, False),
    ("description: - text", False, False),
    ("description: Fix\n  it: now", False, False),
    ("description: Text\n\ttools: Read", False, False),
    ("description: Text\nhello", False, False),
    ("description: Text\n- x", False, False),
    ("description:Text", False, False),
    ("description:", False, False),
    ("description: # Text", False, False),
    ("description: [a, b]", False, False),
    ("description: 123", False, False),
    ("description: true", False, False),
    ("description: null", False, False),
    ('description: Text\ntools: "Read" and', False, False),
)


def role(name, form):
    return "---\nname: %s\n%s\n---\nDo it.\n" % (name, form)


def surroundings(server, top):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
    env.update(ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % server.server_port, ANTHROPIC_API_KEY="dummy",
               CLAUDE_CONFIG_DIR=os.path.join(top, "config"), CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
    return env


def listed(claude):
    """The rows of FORMS that this Claude Code answers in another way."""
    top = tempfile.mkdtemp(prefix="roster check ")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
    server.seen = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        folder = os.path.join(top, ".claude", "agents")
        os.makedirs(folder)
        for n, form in enumerate(FORMS):
            for kind, end in (("plain", "\n"), ("windows", "\r\n")):
                name = "%s-%d" % (kind, n)
                with open(os.path.join(folder, name + ".md"), "w", encoding="utf-8", newline=end) as f:
                    f.write(role(name, form[0]))
        out = subprocess.run([claude, "-p", "Hello", "--setting-sources", "project", "--strict-mcp-config", "--output-format",
                              "stream-json", "--verbose"], cwd=top, env=surroundings(server, top), stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90).stdout.decode("utf-8", "replace")
        first = [e for e in map(json.loads, out.splitlines()) if e.get("subtype") == "init"][0]
        return [f[0] for n, f in enumerate(FORMS) if f[1:] != tuple("%s-%d" % (k, n) in first["agents"] for k in ("plain", "windows"))]
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(top, ignore_errors=True)


def once(claude, hook_folder):
    """(advice reached the model, the agent ran, rows in the log)"""
    top = tempfile.mkdtemp(prefix="roster check ")               # a space in the path, on purpose
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
    server.seen = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        project, log = os.path.join(top, "project"), os.path.join(top, "launches.jsonl")
        source = os.path.join(agent_roster.HERE, "example")
        target = agent_roster.Target(os.path.join(project, ".claude", "agents"))
        built = agent_roster.build(source)
        target.install(built, target.plan(built))
        entry = agent_roster.settings(source, log)
        hook = entry["hooks"]["PreToolUse"][0]["hooks"][0]
        hook["args"] = [hook_folder if x == agent_roster.HERE else x for x in hook["args"]]
        with open(os.path.join(project, ".claude", "settings.json"), "w", encoding="utf-8") as f:
            json.dump(entry, f)
        subprocess.run([claude, "-p", "START-CHECK", "--allowedTools", "Agent", "--max-turns", "3", "--setting-sources", "project",
                        "--strict-mcp-config"], cwd=project, env=surroundings(server, top), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=90)
        after = [x for x in server.seen if "tool_result" in x]
        rows = agent_roster.read(log).splitlines() if os.path.exists(log) else []
        return (any("Best fit by its description: systems-engineer" in x for x in after),
                any("Say AGENT-RAN." in x and "START-CHECK" not in x for x in server.seen), len(rows))
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(top, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--claude", type=os.path.expanduser, default=shutil.which("claude"))
    a = ap.parse_args()
    if not a.claude:
        print("claude is not on PATH (use --claude)")
        return 2
    print(subprocess.run([a.claude, "--version"], stdout=subprocess.PIPE, text=True).stdout.strip())
    good = True
    for name, folder, wanted in (("hook installed", agent_roster.HERE, (True, True, 1)),
                                 ("hook folder gone", os.path.join(agent_roster.HERE, "gone"), (False, True, 0))):
        got = once(a.claude, folder)
        good &= got == wanted
        print("%s: advice reached the model %s, agent ran %s, log rows %d: %s" % ((name,) + got + ("as expected" if got == wanted else "NOT AS EXPECTED",)))
    other = listed(a.claude)
    print("role files listed: " + ("as expected, %d forms" % len(FORMS) if not other else "NOT AS EXPECTED for %s" % other))
    return 0 if good and not other else 1


if __name__ == "__main__":
    sys.exit(main())
