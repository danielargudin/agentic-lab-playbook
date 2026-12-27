#!/usr/bin/env python3
"""PreToolUse hook for agent launches in Claude Code: suggests a specialist, logs the launch, never blocks.

It reads the launch from standard input. For a generic agent it prints advice; Claude Code gives that text to the
model that launches. It prints no permission decision and always exits 0, so the normal permission checks stay as
they are. The log holds a time, eight characters of the session id and known role names, never the description or
the prompt. `python agent_roster.py settings` prints the entry for settings.json.
"""
import json
import os
import sys
import time

HOME = os.path.expanduser("~")
AGENTS = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude"), "agents")


def on_this_machine(path):
    """False for a Windows network folder: listing one that is down can hold up the launch for many seconds."""
    if not isinstance(path, str) or not os.path.isabs(path):
        return False
    drive = os.path.splitdrive(path)[0]
    if os.name != "nt" or drive.lower() == os.path.splitdrive(HOME)[0].lower():
        return True
    if not drive.endswith(":"):
        return False
    import ctypes
    return ctypes.windll.kernel32.GetDriveTypeW(drive + "\\") != 4      # 4 is a network drive


def installed(*folders):
    names = set()
    for d in folders:
        try:
            names |= {f[:-3].lower() for f in os.listdir(d) if f.lower().endswith(".md")}
        except OSError:
            pass
    return names - {"readme"}


def project_folders(cwd):
    """Where Claude Code 2.1.265 finds a project's roles: the folder of the session and each one above it, up to the top
    of the repository. Outside a repository it goes up to the home folder, which it leaves out."""
    found, home = [], os.path.normcase(HOME)
    while on_this_machine(cwd) and os.path.normcase(cwd) != home:
        found.append(os.path.join(cwd, ".claude", "agents"))
        up = os.path.dirname(cwd)
        if up == cwd or os.path.exists(os.path.join(cwd, ".git")):
            break
        cwd = up
    return found


def advise(description, roster, known):
    """(text, [suggested roles]) for a generic launch."""
    import agent_roster
    start = "Agent launch advice (not a block): this is a generic agent. "
    top = [r for _, r in agent_roster.rank(description, roster, known)[:3]]
    if not top:
        usable = [r["role"] for r in roster if r["role"] in known]
        return (start + "No specialist matches the description. Installed: %s." % ", ".join(usable) if usable else ""), []
    text = start + "Best fit by its description: %s (%s)." % (top[0]["role"], top[0]["use_when"])
    if top[1:]:
        text += " Next: %s." % ", ".join(r["role"] for r in top[1:])
    text += " Launch it by name if it fits."
    if top[0]["reviewer"] != top[0]["role"]:
        text += " Finished work then goes to a separate %s." % top[0]["reviewer"]
    return text, [r["role"] for r in top]


def decide(event, roster):
    """(log row, advice), or (None, '') when this is not an agent launch."""
    import agent_roster
    if not isinstance(event, dict) or event.get("tool_name") not in ("Agent", "Task"):
        return None, ""
    given = event.get("tool_input")
    given = given if isinstance(given, dict) else {}
    kind = given.get("subagent_type") or ""
    kind = kind.lower() if isinstance(kind, str) else "other"
    known = installed(*[AGENTS] * on_this_machine(AGENTS), *project_folders(event.get("cwd")))
    advice, picks = "", []
    if kind in agent_roster.GENERIC:
        source, role = "none", ""
        advice, picks = advise(given.get("description"), roster, known)
    else:
        source = "builtin" if kind in agent_roster.BUILTIN else "named"
        role = kind if kind in known or source == "builtin" else "other"
    session = str(event.get("session_id") or "")[:8].lower()
    row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "session": "" if session.strip("0123456789abcdef-") else session,
           "role": role, "source": source, "suggested": picks}
    return row, advice


def append(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
    try:
        if os.name != "nt":
            os.write(fd, data)
            return
        # On Windows an append is a seek and then a write, so launches at the same moment need a lock.
        # Lock one byte far past the end; after about 0.1 s write without it.
        import msvcrt
        far, held = 1 << 40, False
        for _ in range(8):
            try:
                os.lseek(fd, far, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                held = True
                break
            except OSError:
                time.sleep(0.01)
        try:
            os.write(fd, data)
        finally:
            if held:
                os.lseek(fd, far, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def main(argv=None):
    """Always returns: a fault here must never stop a launch."""
    try:
        argv = sys.argv[1:] if argv is None else argv
        options = dict(zip(argv[::2], argv[1::2]))
        event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace"))
        import agent_roster
        try:
            roster = agent_roster.load_roster(options["--roster"])
        except (OSError, ValueError, KeyError):         # no advice without a roster, but still a log row
            roster = []
        row, advice = decide(event, roster)
        if advice:
            sys.stdout.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "additionalContext": advice}}))
            sys.stdout.flush()
        if row and options.get("--log"):
            append(options["--log"], (json.dumps(row) + "\n").encode("ascii"))
    except Exception:
        pass


if __name__ == "__main__":
    main()
