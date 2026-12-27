#!/usr/bin/env python3
"""Ask the Claude Code program which skills it lists for a clean clone of this repository.

    python docs/receipts/skill_load_check.py [--claude PATH] [--out docs/receipts/skill-load.json]

Claude Code prints the list in its first ("init") message, before a model is asked. The run here gets an empty
configuration folder and no account variables, so it is not signed in and no model answers. It is started three
times: in the clone as it is, in an empty project with the skills copied to .claude/skills/ (as the README says),
and in an empty project with --plugin-dir pointing at the clone.
Exit 0: every skill is listed in the last two. 1: one is missing, or the program was signed in. 2: no list.
Listed is not used: this shows that the program found the files, not that a skill was run or that it helps.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ARGS = ["-p", "x", "--max-turns", "1", "--strict-mcp-config", "--no-session-persistence", "--output-format", "stream-json",
        "--verbose", "--setting-sources", "project"]
PRIVATE = ("CLAUDE", "ANTHROPIC", "AWS_", "GOOGLE", "VERTEX", "AZURE", "FOUNDRY")


def ask(claude, folder, config, extra):
    """The init message, and whether the program said that it is not signed in."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(PRIVATE)}
    env.update(CLAUDE_CONFIG_DIR=config, DISABLE_AUTOUPDATER="1", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
    p = subprocess.run([claude] + ARGS + extra, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace", timeout=180)
    said = [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]
    init = next((x for x in said if x.get("subtype") == "init"), None)
    return init, any("Not logged in" in str(x.get("result")) for x in said)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--claude", default=shutil.which("claude"))
    ap.add_argument("--out", help="write the receipt to this file")
    a = ap.parse_args(argv)
    if not a.claude:
        print("NO LIST: claude is not on PATH (use --claude)")
        return 2
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        clone, copied, empty, config = (os.path.join(work, n) for n in ("clone", "copied", "empty", "config"))
        subprocess.run(["git", "clone", "-q", ROOT, clone], check=True)
        for folder in (empty, config):
            os.mkdir(folder)
        shutil.copytree(os.path.join(clone, "skills"), os.path.join(copied, ".claude", "skills"))
        names = sorted(os.listdir(os.path.join(clone, "skills")))
        listed, versions, signed_in = {}, set(), False
        for how, folder, extra, prefix in (("clone as it is", clone, [], ""), ("copied to .claude/skills", copied, [], ""),
                                           ("--plugin-dir", empty, ["--plugin-dir", clone], "clone:")):
            init, no_account = ask(a.claude, folder, config, extra)
            if init is None:
                print("NO LIST: no init message (%s)" % how)
                return 2
            listed[how] = [n for n in names if prefix + n in init.get("skills", [])]
            versions.add(init.get("claude_code_version"))
            signed_in |= not no_account
        hashes = {}
        for n in names:
            with open(os.path.join(clone, "skills", n, "SKILL.md"), "rb") as f:
                hashes[n] = hashlib.sha256(f.read()).hexdigest()[:16]
        commit = subprocess.run(["git", "-C", clone, "rev-parse", "HEAD"], stdout=subprocess.PIPE, text=True).stdout.strip()
    receipt = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "commit": commit,
               "claude_code_version": sorted(versions), "signed_in": signed_in, "system": sys.platform,
               "skills": hashes, "listed": listed}
    text = json.dumps(receipt, indent=1) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(text, end="")
    return 1 if signed_in or any(listed[how] != names for how in list(listed)[1:]) else 0


if __name__ == "__main__":
    sys.exit(main())
