#!/usr/bin/env python3
"""Does a real Claude Code run this hook, hand its advice to the model, and still launch the agent?

    python claude_code_check.py [--claude PATH]

No account, no cost: a small server on 127.0.0.1 plays the model. It asks for one generic agent described as
"Fix the login test", and the check then looks for the advice in the next request that Claude Code sends. It runs twice,
the second time with the hook's folder gone. Everything is in a temporary folder with its own settings; the key is a dummy.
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
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
        env.update(ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % server.server_port, ANTHROPIC_API_KEY="dummy",
                   CLAUDE_CONFIG_DIR=os.path.join(top, "config"), CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
        subprocess.run([claude, "-p", "START-CHECK", "--allowedTools", "Agent", "--max-turns", "3", "--setting-sources", "project",
                        "--strict-mcp-config"], cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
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
    ap.add_argument("--claude", default=shutil.which("claude"))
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
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
