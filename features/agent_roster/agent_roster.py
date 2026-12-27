#!/usr/bin/env python3
"""agent_roster: one source for specialist agent roles: suggest, install, check for drift, roll back, count, measure.

A source folder holds `roster.tsv` (one row per role), `roles/<role>.md` and `blocks/<name>.md`. A line
`@include NAME` in a role becomes the text of that block, so shared rules are written once.

  python agent_roster.py suggest "Fix the login test"         the best roles for a job
  python agent_roster.py lint                                 faults in the source
  python agent_roster.py install --target DIR [--apply]       show the plan; with --apply back up and write
  python agent_roster.py check --target DIR                   exit 1 when DIR differs from the source
  python agent_roster.py rollback BACKUP                      put a backup back
  python agent_roster.py settings --log FILE                  the hook entry for Claude Code's settings.json
  python agent_roster.py scorecard LOG                        what the launch log shows
  python agent_roster.py evaluate LABELLED.tsv [--part hold]  how often the suggestion is right

`--source DIR` picks the source folder; the default is `example/`, which is made up.
Exit codes: 0 ok, 1 drift, faults or refused, 2 bad input. Standard library only, no network.
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GENERIC = {"", "general-purpose", "claude"}
BUILTIN = {"explore", "plan", "fork", "claude-code-guide", "statusline-setup"}
COLUMNS = ("role", "use_when", "triggers", "reviewer")
FIRST_WORD = 3
_WORDS = re.compile(r"[a-z0-9']+")
_INCLUDE = re.compile(r"^@include\b[ \t]*(\S*)[ \t]*\n?", re.M)
_ROLE = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
_SETTING = re.compile(r"([^\s:#][^:]*?)[ \t]*:(?:[ \t]+(.*)|$)")
_COMMENT = re.compile(r"(^|\s)#.*")
_QUOTED = re.compile(r"""("(?:[^"\\]|\\(?:[0abtnvfreN_LP "/\t\n\\]|x[\da-fA-F]{2}|u[\da-fA-F]{4}|U[\da-fA-F]{8}))*"|'(?:[^']|'')*')\s*(#.*)?""")
_NOT_TEXT = re.compile(r"~?|null|true|false|[-+]?((\d+\.?\d*|\.\d+)(e[-+]?\d+)?|0x[\da-f]+|\.inf)|\.nan|\[[^][]*\]|\{[^{}]*\}", re.I)


class RosterError(ValueError):
    pass


# --- routing -----------------------------------------------------------------------------------------------

def load_roster(path):
    """Rows as dicts. Extra columns are allowed. Raises RosterError when a needed column or cell, or every row, is missing."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        rows = list(reader)
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise RosterError("%s: no column %s" % (path, ", ".join(missing)))
    for n, r in enumerate(rows, 2):
        if any(r[c] is None for c in COLUMNS):
            raise RosterError("%s row %d: too few cells" % (path, n))
    if not rows:
        raise RosterError("%s: no role in it" % path)
    return rows


def words(text):
    return " ".join(_WORDS.findall(text[:400].lower())) if isinstance(text, str) else ""


def score(triggers, text):
    """Points for one role. Triggers are separated by |:

    word    the whole word or phrase: one point per word       ^word   only as the first word: 3 points
    word*   any word that starts with it                       ~word   a vague word such as "make": half a point
    """
    total = 0
    for t in filter(None, triggers.split("|")):
        first, vague, stem = t.startswith("^"), t.startswith("~"), t.endswith("*")
        body = t.strip("^~*")
        if first:
            hit = text.startswith(body) if stem else (text + " ").startswith(body + " ")
        else:
            hit = (" " + body if stem else " " + body + " ") in " " + text + " "
        if hit:
            total += FIRST_WORD if first else 0.5 if vague else body.count(" ") + 1
    return total


def rank(description, roster, allowed=None):
    """[(points, row)], best first, only roles with a hit. A tie goes to the earlier row, so put busy roles first."""
    text = words(description)
    found = [(score(r["triggers"], text), r) for r in roster if allowed is None or r["role"] in allowed] if text else []
    return sorted((x for x in found if x[0]), key=lambda x: -x[0])


# --- the source --------------------------------------------------------------------------------------------

def read(path):
    """Text with plain line endings and no byte order mark: a checkout's line-ending setting must never count as a change."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return f.read().replace("\r\n", "\n")


def role_files(folder):
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(".md") and f.lower() != "readme.md"
                  and os.path.isfile(os.path.join(folder, f)))


def build(source):
    """{file name: finished text} for every role in the source."""
    def block(m):
        path = os.path.join(source, "blocks", m.group(1) + ".md")
        if not os.path.isfile(path):
            raise RosterError("%s: no block called '%s'" % (f, m.group(1)))
        return read(path).strip("\n") + "\n"

    built = {}
    for f in role_files(os.path.join(source, "roles")):
        built[f] = _INCLUDE.sub(block, read(os.path.join(source, "roles", f)))
    if not built:                                   # an empty source must not read as "no faults" or "no drift"
        raise RosterError("no role file in %s" % os.path.join(source, "roles"))
    return built


def inspect(role, block):
    """(faults, notes) of one settings block. Claude Code leaves a role that it cannot read out of its list without a word.

    Not a YAML reader. `FORMS` in claude_code_check.py holds what the real program accepts and drops.
    """
    settings, faults, notes = [], [], []
    for line in block.split("\n"):
        found = _SETTING.fullmatch(line)
        if line[:1] in " \t" or line.startswith(("- ", "]", "}")) and settings:   # goes on with the setting above; also an empty line
            if settings:
                settings[-1][1] += "\n" + line
        elif found:
            settings.append([found[1], found[2] or ""])
        elif line[0] != "#":
            faults.append("the settings line '%s' is not 'name: value'" % line)
    values = dict(settings)
    for key, value in settings:
        value = value.strip() if value[:1] != "\n" else value
        first, _, rest = value.partition("\n")
        plain = _COMMENT.sub("", first).strip()
        if first[:1] in ('"', "'") and first:
            broken = not _QUOTED.fullmatch(value)
        else:
            broken = plain[:1] not in ("", "|", ">") and bool(
                re.search(r":(\t|$)", plain) or re.match(r"[-?](\s|$)", plain) or plain[0] not in "[{" and re.search(r":(\s|$)|(?m:^- )", rest))
            if not broken and (": " in plain or plain[:1] in tuple("*@%`") or plain[:1] in ("[", "{") and _COMMENT.sub("", value).strip()[-1] not in "]}"):
                notes.append("'%s' is read only while the file has plain line endings, not Windows ones; put the value in quotes" % key)
        if broken or key in ("name", "description") and first and _NOT_TEXT.fullmatch(plain):
            faults.append("'%s' cannot be read as text; put the value in quotes" % key)
    name = _COMMENT.sub("", values.get("name", "")).strip()
    if name not in (role, '"%s"' % role, "'%s'" % role):
        faults.append("the name in the settings block is not '%s'" % role)
    if not values.get("description", "").strip():
        faults.append("no description")
    return faults, notes


def lint(source):
    """(faults, notes). A fault makes a role unusable or sets the roster and the role files apart."""
    built, roster, faults, notes = build(source), load_roster(os.path.join(source, "roster.tsv")), [], []
    names = [r["role"] for r in roster]
    for f, text in built.items():
        role = f[:-3]
        head = re.split(r"(?m)^---[ \t]*\n", text, maxsplit=2)
        if not _ROLE.fullmatch(role):
            faults.append("%s: use small letters, digits and hyphens in the file name" % f)
        if len(head) < 3 or head[0]:
            faults.append("%s: does not start with a --- block of settings" % f)
        else:
            for found, into in zip(inspect(role, head[1]), (faults, notes)):
                into += ["%s: %s" % (f, x) for x in found]
            if not head[2].strip():
                faults.append("%s: no instructions" % f)
        if role not in names:
            faults.append("%s: no row in roster.tsv, so it is never suggested" % f)
    for r in roster:
        if r["role"] + ".md" not in built:
            faults.append("roster.tsv: %s has no file in roles/" % r["role"])
        if r["reviewer"] not in names:
            faults.append("roster.tsv: the reviewer of %s is '%s', which is not in the roster" % (r["role"], r["reviewer"]))
        if names.count(r["role"]) > 1:
            faults.append("roster.tsv: %s is there more than once" % r["role"])
        for t in r["triggers"].split("|"):
            if not t.strip("^~*") or words(t.strip("^~*")) != t.strip("^~*"):
                faults.append("roster.tsv: %s has the trigger '%s', which can never match" % (r["role"], t))
    return list(dict.fromkeys(faults)), notes


# --- install, drift, rollback -----------------------------------------------------------------------------

def digest(text):
    import hashlib
    return hashlib.sha256(text.encode("utf-8") if isinstance(text, str) else text.replace(b"\r\n", b"\n")).hexdigest()


def raw(path):
    with open(path, "rb") as f:
        return f.read()


def live(folder):
    """{file name: hash}. Reads bytes, so somebody else's file in another encoding is no obstacle."""
    return {f: digest(raw(os.path.join(folder, f))) for f in role_files(folder)} if os.path.isdir(folder) else {}


def load_json(path, default=None):
    import json
    try:
        return json.loads(read(path))
    except FileNotFoundError:
        return default


def write(path, data):
    """Write beside the target, then swap, so nobody reads half a file. Waits a moment for a file that is open."""
    import time
    tmp = path + ".new"
    with open(tmp, "wb") as f:
        f.write(data)
    for left in range(5, -1, -1):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:                     # Windows: another program has the file open
            if not left:
                os.remove(tmp)
                raise
            time.sleep(0.05)


def dump(path, value):
    import json
    write(path, json.dumps(value, indent=1, sort_keys=True).encode("utf-8"))


class Target:
    """One folder of installed roles. Its records and backups are kept beside it, in `agent-roster-state/<name of the folder>`,
    so two targets in one folder never read each other's record."""

    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.state = os.path.join(os.path.dirname(self.folder), "agent-roster-state", os.path.basename(self.folder))
        self.manifest_file = os.path.join(self.state, "manifest.json")    # what we installed last
        self.pending_file = os.path.join(self.state, "pending.json")      # there only while files are being written

    def path(self, name):
        return os.path.join(self.folder, name)

    def pending(self):
        """What an install that is running, or was cut off, had set out to write; {} when there is none."""
        try:
            return load_json(self.pending_file, {})
        except ValueError:
            raise RosterError("%s is damaged, so that install had not written any role yet; delete the file" % self.pending_file) from None

    def plan(self, built, accept=()):
        have, ours = live(self.folder), load_json(self.manifest_file, {})
        want = {f: digest(t) for f, t in built.items()}
        small = {f.lower() for f in want}
        differ = [f for f in want if f in have and have[f] != want[f]]
        mine = [f for f in differ if have[f] == ours.get(f) or have[f] in accept]
        # Windows and macOS ignore capitals: writing writer.md would replace a Writer.md.
        clash = [f for f in have if f not in want and f.lower() in small]
        absent = [f for f in want if f not in have and f not in {c.lower() for c in clash}]
        return {"have": have, "want": want, "same": [f for f in want if have.get(f) == want[f]],
                "new": [f for f in absent if f not in ours], "put back": [f for f in absent if f in ours],
                "update": mine, "changed outside the source": [f for f in differ if f not in mine],
                "same name but for capitals": clash,
                "no longer in the source": [f for f in have if f in ours and f not in want],
                "not ours": [f for f in have if f not in ours and f not in want and f not in clash]}

    def backup(self, note):
        import shutil
        import time
        base = os.path.join(self.state, "backups", time.strftime("%Y%m%d-%H%M%S"))
        folder, n = base, 1
        while os.path.exists(folder):
            n += 1
            folder = "%s-%d" % (base, n)
        os.makedirs(os.path.join(folder, "files"))
        files = live(self.folder)
        for f in files:
            shutil.copy2(self.path(f), os.path.join(folder, "files", f))
        if live(os.path.join(folder, "files")) != files or live(self.folder) != files:
            raise RosterError("a role file changed while it was being copied; nothing was changed")
        dump(os.path.join(folder, "backup.json"),
             {"note": note, "target": self.folder, "files": files, "manifest": load_json(self.manifest_file, {})})
        return folder

    def install(self, built, plan):
        """Write the planned files. On any failure the files already written are put back."""
        import json
        todo = plan["new"] + plan["put back"] + plan["update"]
        manifest = dict(load_json(self.manifest_file, {}), **plan["want"])
        if not todo:
            if manifest != load_json(self.manifest_file, {}):
                os.makedirs(self.state, exist_ok=True)
                dump(self.manifest_file, manifest)
            return None
        os.makedirs(self.folder, exist_ok=True)
        saved, done = self.backup("before install"), []
        try:
            with open(self.pending_file, "x", encoding="utf-8") as f:     # also stops a second install at the same time
                json.dump({"backup": saved, "files": {f: plan["want"][f] for f in todo}}, f)
        except FileExistsError:
            raise RosterError("another install is running or was cut off; nothing was changed") from None
        try:
            for f in todo:
                if live_one(self.path(f)) != plan["have"].get(f):
                    raise RosterError("%s was changed during the install" % f)
                write(self.path(f), built[f].encode("utf-8"))
                done.append(f)
            dump(self.manifest_file, manifest)
        except (OSError, ValueError, KeyboardInterrupt) as e:
            stuck = [f for f in reversed(done) if not self._undo(f, plan, saved)]
            why = "install stopped: %s" % (e or type(e).__name__)
            if stuck:
                raise RosterError("%s\ncould not put back: %s\nfinish with: %s" % (why, ", ".join(stuck), undo_command(saved))) from None
            os.remove(self.pending_file)
            raise RosterError(why + "\nevery file already written was put back") from None
        os.remove(self.pending_file)
        return saved

    def _undo(self, f, plan, saved):
        try:
            if live_one(self.path(f)) != plan["want"][f]:
                return False                                              # edited since: leave it alone
            if f in plan["have"]:
                write(self.path(f), raw(os.path.join(saved, "files", f)))
            else:
                set_aside(self.path(f), saved)
            return True
        except (OSError, ValueError):
            return False


def live_one(path):
    return digest(raw(path)) if os.path.exists(path) else None


def set_aside(path, backup):
    """Files are moved into a backup folder, never deleted."""
    os.makedirs(os.path.join(backup, "removed"), exist_ok=True)
    os.replace(path, os.path.join(backup, "removed", os.path.basename(path)))


def undo_command(backup):
    return 'python "%s" rollback "%s"' % (os.path.abspath(__file__), backup)


def rollback(backup):
    """Put a backup back. Returns lines that say what happened."""
    backup = os.path.abspath(backup)
    record = load_json(os.path.join(backup, "backup.json"))
    if not record:
        raise RosterError("no backup.json in %s" % backup)
    if live(os.path.join(backup, "files")) != record["files"]:
        raise RosterError("the files of this backup no longer match its record; nothing was changed")
    t = Target(record["target"])
    if os.path.normcase(os.path.dirname(os.path.dirname(backup))) != os.path.normcase(t.state):
        raise RosterError("this backup was moved; it belongs in %s" % os.path.join(t.state, "backups"))
    ours = dict(load_json(t.manifest_file, {}), **t.pending().get("files", {}))
    now, lines = live(t.folder), []
    safety = t.backup("before rollback to " + os.path.basename(backup))
    try:
        _put_back(t, backup, record, ours, now, safety, lines)
    except OSError as e:                              # most often Windows with a role open in another program
        raise RosterError("rollback stopped: %s\nit is partly done; close the file, then finish with:\n%s" % (e, undo_command(backup))) from None
    return lines + ["rolled back; the files from just before are in %s" % safety]


def _put_back(t, backup, record, ours, now, safety, lines):
    for f, old in record["files"].items():
        if f in now and now[f] not in (old, ours.get(f)):
            lines.append("replaced %s, which was edited since; that text is in %s" % (f, os.path.join(safety, "files")))
        data = raw(os.path.join(backup, "files", f))
        if f not in now or raw(t.path(f)) != data:
            write(t.path(f), data)
    for f in now:
        if f not in record["files"]:
            if f in ours:
                set_aside(t.path(f), safety)
                lines.append("moved out %s%s" % (f, "" if now[f] == ours[f] else ", which was edited since"))
            else:
                lines.append("kept %s, which this tool did not install" % f)
    dump(t.manifest_file, record["manifest"])
    if os.path.exists(t.pending_file):
        os.remove(t.pending_file)


# --- measuring ---------------------------------------------------------------------------------------------

def part_of(description):
    """'hold' for about a third, by hash. Digits and punctuation are ignored, so a repeat never sits on both sides."""
    key = " ".join(re.sub(r"[^a-z ]+", " ", description.lower()).split())
    return "hold" if int(digest(key), 16) % 3 == 0 else "train"


def evaluate(rows, common, roster):
    """Counts for the suggestion and for always naming the most common roles in `common`, best known first."""
    c = dict.fromkeys(("n", "first", "three", "none", "common_first", "common_three"), 0)
    for r in rows:
        picks = [x["role"] for _, x in rank(r["description"], roster)][:3]
        c["n"] += 1
        c["first"] += picks[:1] == [r["role"]]
        c["three"] += r["role"] in picks
        c["none"] += not picks
        c["common_first"] += common[:1] == [r["role"]]
        c["common_three"] += r["role"] in common[:3]
    return c


def most_common(rows):
    seen = [r["role"] for r in rows]
    return sorted(dict.fromkeys(seen), key=lambda x: -seen.count(x))


def scorecard(lines, roster):
    """Tables from the hook's log. It knows about launches only: not whether a job finished or was any good."""
    import json
    days, roles, n, bad = {}, {}, 0, 0
    for line in filter(str.strip, lines):
        try:
            r = json.loads(line)
            day, role, generic = r["ts"][:10], r["role"] or "(generic)", r["source"] == "none"
        except (ValueError, KeyError, TypeError):
            bad += 1
            continue
        n += 1
        d = days.setdefault(day, [0, 0])
        d[0] += 1
        d[1] += generic
        roles[role] = roles.get(role, 0) + 1
    reviewers = {r["reviewer"] for r in roster}
    names = [r["role"] for r in roster]
    reviewed = {r["role"] for r in roster if r["reviewer"] not in ("", r["role"])}      # a reviewer can have a reviewer too
    count = lambda wanted: str(sum(roles.get(x, 0) for x in wanted))  # noqa: E731
    out = [["day_utc", "launches", "generic", "generic_pct"]]
    out += [[k, str(total), str(g), "%.1f" % (100 * g / total)] for k, (total, g) in sorted(days.items())]
    out += [[], ["role", "launches", "share_pct"]]
    out += [[k, str(v), "%.1f" % (100 * v / n)] for k, v in sorted(roles.items(), key=lambda x: (-x[1], x[0]))]
    # Two plain counts, not a coverage figure: a log of launches cannot tell which job a reviewer looked at.
    out += [[], ["launches of roles that have a separate reviewer: " + count(reviewed)],
            ["launches of reviewers: " + count(reviewers)],
            ["never launched: " + (", ".join(x for x in names if x not in roles) or "none")],
            ["lines that could not be read: %d" % bad]]
    return out, n


# --- the hook entry and the command line -------------------------------------------------------------------

# Python exits 2 when its script is missing, and exit 2 blocks the launch. This starter does nothing instead.
STARTER = ("import os, sys\n"
           "folder = sys.argv[1]\n"
           "if os.path.isfile(os.path.join(folder, 'launch_hook.py')):\n"
           "    sys.path.insert(0, folder)\n"
           "    import launch_hook\n"
           "    launch_hook.main(sys.argv[2:])\n")


def settings(source, log, python=sys.executable):
    args = ["-I", "-S", "-c", STARTER, HERE, "--roster", os.path.abspath(os.path.join(source, "roster.tsv")),
            "--log", os.path.abspath(log)]
    hook = {"type": "command", "command": python, "args": args, "timeout": 5}
    return {"hooks": {"PreToolUse": [{"matcher": "Agent|Task", "hooks": [hook]}]}}


def show(plan):
    for label in ("new", "put back", "update", "changed outside the source", "same name but for capitals",
                  "no longer in the source", "not ours"):
        for f in plan[label]:
            print("  %s: %s%s" % (label, f, "  sha256 " + plan["have"][f] if label.startswith("changed") else ""))
    print("  already current: %d" % len(plan["same"]))


def run(a):
    import json
    roster_file = os.path.join(a.source, "roster.tsv")
    if a.cmd == "suggest":
        found = rank(a.description, load_roster(roster_file))
        for points, r in found[:3]:
            print("%-20s %4g  %s" % (r["role"], points, r["use_when"]))
        if not found:
            print("no role matches")
        return 0
    if a.cmd == "rollback":
        print("\n".join(rollback(a.backup)))
        return 0
    if a.cmd == "scorecard":
        with open(a.log, encoding="utf-8", errors="replace") as f:
            table, n = scorecard(f, load_roster(roster_file))
        if not n:
            raise RosterError("no launch could be read from %s" % a.log)
        print("\n".join("\t".join(x) for x in table))
        return 0
    if a.cmd == "evaluate":
        if a.errors and a.part == "hold":
            raise RosterError("--errors is for the train part: words written after reading the held-out misses are not tested by them")
        with open(a.labelled, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        if not rows or not all(r.get("description") and r.get("role") for r in rows):
            raise RosterError("%s needs the columns description and role, filled in on every row" % a.labelled)
        roster = load_roster(roster_file)
        common = most_common([r for r in rows if part_of(r["description"]) == "train"] if a.part else rows)
        rows = [r for r in rows if not a.part or part_of(r["description"]) == a.part]
        if not rows:
            raise RosterError("no row falls in the %s part" % a.part)
        c = evaluate(rows, common, roster)
        share = lambda k: "%d of %d (%.0f%%)" % (c[k], c["n"], 100 * c[k] / c["n"])  # noqa: E731
        print("right with the first suggestion:  %s\nright within three suggestions:   %s\nno suggestion:                    %s"
              % (share("first"), share("three"), share("none")))
        print("always naming the most common role: %s\nalways naming the three most common: %s" % (share("common_first"), share("common_three")))
        if a.errors:
            for r in rows:
                picks = [x["role"] for _, x in rank(r["description"], roster)][:3]
                if picks[:1] != [r["role"]]:
                    print("  wanted %s, got %s: %s" % (r["role"], ", ".join(picks) or "nothing", r["description"]))
        return 0
    faults, notes = lint(a.source)
    for note in notes:
        print("note: " + note, file=sys.stderr)
    if faults:
        print("\n".join(["the source has faults; nothing was changed"] + faults))
        return 1
    if a.cmd == "lint":
        print("no faults in %d roles" % len(build(a.source)))
        return 0
    if a.cmd == "settings":
        print(json.dumps(settings(a.source, a.log), indent=2))
        return 0
    built, t = build(a.source), Target(a.target)
    pending = t.pending()
    if pending:
        print("an install is running or was cut off; if it is not running, put it back first:\n" + undo_command(pending["backup"]))
        return 1
    if a.cmd == "check" and not os.path.isdir(t.folder):
        raise RosterError("no folder %s" % t.folder)
    plan = t.plan(built, getattr(a, "accept", ()))
    print(t.folder)
    show(plan)
    if a.cmd == "check":
        drift = any(plan[k] for k in plan if k not in ("have", "want", "same", "not ours"))
        print("DRIFT" if drift else "no drift")
        return int(drift)
    if plan["changed outside the source"] or plan["same name but for capitals"]:
        print("refused, nothing was changed: carry an outside change into the source, or give its hash with --accept; "
              "rename a file that differs only in capitals")
        return 1
    if not a.apply:
        print("this was a dry run; add --apply to write")
        return 0
    saved = t.install(built, plan)
    print("installed; undo with:\n" + undo_command(saved) if saved else "nothing to write")
    return 0


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", default=os.path.join(HERE, "example"), help="folder with roster.tsv, roles/ and blocks/")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("suggest").add_argument("description")
    sub.add_parser("lint")
    s = sub.add_parser("install")
    s.add_argument("--target", required=True)
    s.add_argument("--apply", action="store_true")
    s.add_argument("--accept", action="append", default=[], metavar="SHA256", help="replace this outside change (a backup is kept)")
    sub.add_parser("check").add_argument("--target", required=True)
    sub.add_parser("rollback").add_argument("backup")
    sub.add_parser("settings").add_argument("--log", required=True)
    sub.add_parser("scorecard").add_argument("log")
    s = sub.add_parser("evaluate")
    s.add_argument("labelled")
    s.add_argument("--part", choices=("train", "hold"))
    s.add_argument("--errors", action="store_true", help="also list the misses")
    a = p.parse_args(argv)
    for name in ("source", "target", "log", "backup", "labelled"):
        if hasattr(a, name):
            if not getattr(a, name).strip():                # an unset shell variable arrives as "", which means "here"
                print("ERROR: %s was given an empty value" % (name if name in ("backup", "labelled") else "--" + name), file=sys.stderr)
                return 2
            setattr(a, name, os.path.expanduser(getattr(a, name)))      # cmd and Windows PowerShell pass ~ on as it is
    try:
        return run(a)
    except (OSError, ValueError) as e:            # RosterError and a file that is not UTF-8 are ValueErrors
        print("ERROR: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
