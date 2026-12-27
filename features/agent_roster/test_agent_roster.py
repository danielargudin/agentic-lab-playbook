"""Everything here runs in temporary folders with made-up roles; no agent is launched."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agent_roster as ar  # noqa: E402
import claude_code_check as real  # noqa: E402
import launch_hook as lh  # noqa: E402

MARKER = "zebra-crossing"


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = ar.main(list(args))
    return code, out.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.source = os.path.join(self.d, "source")
        shutil.copytree(os.path.join(HERE, "example"), self.source)
        self.live = os.path.join(self.d, "live", "agents")

    def cmd(self, *args):
        return run("--source", self.source, *args)

    def install(self, *more):
        return self.cmd("install", "--target", self.live, "--apply", *more)

    def check(self):
        return self.cmd("check", "--target", self.live)[0]

    def backup_in(self, text):
        return text.strip().splitlines()[-1].split('rollback "')[1].rstrip('"')

    def bytes(self):
        return {f: ar.raw(os.path.join(self.live, f)) for f in os.listdir(self.live)}

    def edit(self, name, text):
        path = os.path.join(self.source, "roles", name)
        put(path, ar.read(path) + text)


class Routing(Base):
    def setUp(self):
        super().setUp()
        self.roster = ar.load_roster(os.path.join(self.source, "roster.tsv"))

    def names(self, text, allowed=None):
        return [r["role"] for _, r in ar.rank(text, self.roster, allowed)]

    def test_trigger_kinds(self):
        for trigger, text, points in (("log in", "fix the log in page", 2), ("log", "blog", 0), ("deploy*", "deployment", 1),
                                      ("^fix", "fix it", 3), ("^fix", "a fix", 0), ("^fix", "fixture", 0), ("^fix*", "fixture", 3),
                                      ("~make", "make it", 0.5), ("a|b", "a b", 2), ("", "a", 0)):
            self.assertEqual(ar.score(trigger, ar.words(text)), points, (trigger, text))

    def test_best_first_and_a_tie_goes_to_the_earlier_row(self):
        self.assertEqual(self.names("Fix the login test")[0], "systems-engineer")
        self.assertEqual(self.names("docs and a test"), ["systems-engineer", "writer"])

    def test_only_installed_roles_and_no_text(self):
        self.assertEqual(self.names("Fix the login test", {"writer"}), [])
        for nothing in ("", None, 7, "?!"):
            self.assertEqual(self.names(nothing), [])

    def test_a_damaged_roster_is_an_error_not_an_empty_answer(self):
        path = os.path.join(self.source, "roster.tsv")
        for text in ("role\tuse_when\nwriter\tText\n", "role\tuse_when\ttriggers\treviewer\nwriter\tText\n"):
            put(path, text)
            self.assertEqual(self.cmd("suggest", "x")[0], 2)

    def test_lint_finds_a_role_without_a_row_and_a_row_without_a_role(self):
        self.assertEqual(self.cmd("lint")[0], 0)
        os.rename(os.path.join(self.source, "roles", "writer.md"), os.path.join(self.source, "roles", "poet.md"))
        code, out = self.cmd("lint")
        self.assertEqual(code, 1)
        for part in ("poet.md: the name in the settings block", "poet.md: no row", "writer has no file"):
            self.assertIn(part, out)

    def test_lint_refuses_a_trigger_that_cannot_match_and_an_unknown_reviewer(self):
        path = os.path.join(self.source, "roster.tsv")
        put(path, ar.read(path) + "x-role\tUse\tRe-check|ok|\tnobody\n")
        out = self.cmd("lint")[1]
        for part in ("'Re-check', which can never match", "'', which can never match", "'nobody', which is not"):
            self.assertIn(part, out)

    def test_lint_refuses_and_notes_what_claude_code_drops(self):
        """The table holds the answers of the real program; claude_code_check.py asks it again."""
        path = os.path.join(self.source, "roles", "writer.md")
        for form, plain, windows in real.FORMS:
            put(path, real.role("writer", form))
            code, out = self.cmd("lint")
            self.assertEqual((code, "note: " in out), (0 if plain else 1, plain and not windows), (form, out))

    def test_the_name_may_be_quoted_and_must_be_text(self):
        path = os.path.join(self.source, "roles", "writer.md")
        put(path, real.role('"writer"  # note', "description: Text"))
        self.assertEqual(self.cmd("lint")[0], 0)
        for name in ("poet", "'writer", ""):
            put(path, real.role(name, "description: Text"))
            self.assertIn("writer.md: the name in the settings block is not 'writer'", self.cmd("lint")[1], name)
        put(os.path.join(self.source, "roles", "123.md"), real.role("123", "description: Text"))
        self.assertIn("123.md: 'name'", self.cmd("lint")[1])

    def test_a_role_that_only_plain_line_endings_keep_alive_installs_and_is_noted_by_check(self):
        put(os.path.join(self.source, "roles", "writer.md"), real.role("writer", "description: Text: any kind").replace("\n", "\r\n"))
        code, out = self.install()
        self.assertEqual(code, 0, out)
        self.assertNotIn(b"\r", self.bytes()["writer.md"])
        self.assertIn("note: writer.md: 'description'", self.cmd("check", "--target", self.live)[1])

    def test_a_byte_order_mark_is_not_a_fault(self):
        path = os.path.join(self.source, "roles", "writer.md")
        put(path, "\ufeff" + ar.read(path))
        self.assertEqual(self.cmd("lint")[0], 0)

    def test_a_source_without_roles_is_an_error_not_a_pass(self):
        os.makedirs(self.live)
        log = os.path.join(self.d, "log.jsonl")
        put(log, '{"ts": "2026-01-01T10:00:00Z", "role": "writer", "source": "named"}\n')
        for f in os.listdir(os.path.join(self.source, "roles")):
            os.remove(os.path.join(self.source, "roles", f))
        by_file = (("lint",), ("check", "--target", self.live), ("install", "--target", self.live, "--apply"), ("settings", "--log", log))
        for args in by_file:
            with self.subTest("no role file", cmd=args[0]):
                self.assertNotEqual(self.cmd(*args)[0], 0)
        put(os.path.join(self.source, "roster.tsv"), "role\tuse_when\ttriggers\treviewer\n")
        by_row = (("suggest", "fix it"), ("scorecard", log), ("evaluate", os.path.join(self.source, "labelled.tsv")))
        for args in by_file + by_row:
            with self.subTest("nothing at all", cmd=args[0]):
                self.assertEqual(self.cmd(*args)[0], 2)

    def test_a_missing_block_stops_the_build(self):
        self.edit("writer.md", "@include nowhere\n")
        self.assertEqual(self.cmd("lint")[0], 2)


class Install(Base):
    def test_dry_run_writes_nothing(self):
        code, out = self.cmd("install", "--target", self.live)
        self.assertEqual(code, 0)
        self.assertIn("dry run", out)
        self.assertFalse(os.path.exists(os.path.join(self.d, "live")))

    def test_install_check_edit_and_byte_exact_rollback(self):
        mine = "---\r\nname: mine\r\n---\r\nMine.\r\n"
        put(os.path.join(self.live, "mine.md"), mine)
        self.assertEqual(self.check(), 1)
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.check(), 0)
        first = self.bytes()
        self.assertNotIn(b"@include", first["writer.md"])
        self.edit("writer.md", "One more rule.\n")
        self.assertEqual(self.check(), 1)
        code, out = self.install()
        self.assertEqual((code, self.check()), (0, 0))
        self.assertEqual(run("rollback", self.backup_in(out))[0], 0)
        self.assertEqual(self.bytes(), first)
        self.assertEqual(self.bytes()["mine.md"], mine.encode())

    def test_an_outside_change_stops_everything_until_it_is_accepted(self):
        self.install()
        path = os.path.join(self.live, "writer.md")
        put(path, "changed by hand\n")
        self.edit("reviewer.md", "More.\n")
        before = self.bytes()
        code, out = self.install()
        self.assertEqual((code, self.bytes()), (1, before))
        code, out = self.install("--accept", out.split("sha256 ")[1].split()[0])
        self.assertEqual((code, self.check()), (0, 0))
        run("rollback", self.backup_in(out))
        self.assertEqual(ar.read(path), "changed by hand\n")

    def test_line_endings_are_not_a_change(self):
        self.install()
        path = os.path.join(self.live, "writer.md")
        put(path, ar.read(path).replace("\n", "\r\n"))
        self.assertEqual(self.check(), 0)

    def test_a_name_that_differs_only_in_capitals_is_refused(self):
        put(os.path.join(self.live, "Writer.md"), "mine\n")
        self.assertEqual(self.install()[0], 1)
        self.assertEqual(self.bytes(), {"Writer.md": b"mine\n"})

    def test_a_failed_write_puts_everything_back(self):
        self.install()
        before = self.bytes()
        for name in ("reviewer.md", "web-operator.md", "writer.md"):
            self.edit(name, "More.\n")
        for fault in (OSError("disk full"), KeyboardInterrupt()):
            real, calls = ar.write, []

            def failing(path, data):
                if path.startswith(self.live + os.sep):
                    calls.append(path)
                    if len(calls) == 3:
                        raise fault
                real(path, data)

            with mock.patch.object(ar, "write", failing):
                code, out = self.install()
            self.assertEqual((code, self.bytes()), (2, before), out)
            self.assertIn("put back", out)
        self.assertEqual(self.install()[0], 0)

    def test_an_edit_made_during_the_install_is_kept(self):
        self.install()
        self.edit("reviewer.md", "More.\n")
        self.edit("writer.md", "More.\n")
        path, real = os.path.join(self.live, "writer.md"), ar.write

        def late(p, data):
            real(p, data)
            if p.endswith("pending.json") or p.endswith("reviewer.md"):
                put(path, "typed just now\n")

        with mock.patch.object(ar, "write", late):
            self.assertEqual(self.install()[0], 2)
        self.assertEqual(ar.read(path), "typed just now\n")

    def test_a_killed_install_names_the_right_backup(self):
        """The process dies after the first file. The next run must not take a backup of the half-made state."""
        self.install()
        before = self.bytes()
        for name in ("reviewer.md", "writer.md"):
            self.edit(name, "More.\n")
        put(os.path.join(self.source, "roles", "extra.md"), "---\nname: extra\ndescription: d\n---\nDo it.\n")
        with open(os.path.join(self.source, "roster.tsv"), "a", encoding="utf-8") as f:
            f.write("extra\tExtra\textra\treviewer\n")
        code = ("import os, sys; sys.path.insert(0, %r); import agent_roster as a; real = a.write\n"
                "def w(p, d):\n    real(p, d)\n    if p.endswith('extra.md'): os._exit(9)\n"
                "a.write = w; a.main(sys.argv[1:])" % HERE)
        p = subprocess.run([sys.executable, "-B", "-c", code, "--source", self.source, "install", "--target", self.live, "--apply"],
                           stdout=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 9)
        self.assertIn("extra.md", self.bytes())
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("cut off", out)
        self.assertEqual(run("rollback", self.backup_in(out))[0], 0)
        self.assertEqual(self.bytes(), before)
        self.assertEqual(self.install()[0], 0)

    def test_rollback_keeps_a_role_made_by_hand_and_says_what_it_replaced(self):
        saved = self.backup_in(self.install()[1])
        put(os.path.join(self.live, "mine.md"), "mine\n")
        put(os.path.join(self.live, "writer.md"), "edited\n")
        code, out = run("rollback", saved)
        self.assertEqual((code, self.bytes()), (0, {"mine.md": b"mine\n"}))
        self.assertIn("kept mine.md", out)
        self.assertIn("moved out writer.md, which was edited since", out)
        safety = out.strip().rsplit(" in ", 1)[1]
        self.assertEqual(ar.read(os.path.join(safety, "files", "writer.md")), "edited\n")

    def test_two_targets_in_one_folder_share_no_record(self):
        """One record for both: a rollback of the first moved out a file made by hand, because the second has a role of that name."""
        other = os.path.join(self.d, "live", "agents-b")
        put(os.path.join(self.live, "writer.md"), "by hand\n")
        saved = self.backup_in(self.install("--accept", ar.digest("by hand\n"))[1])
        put(os.path.join(self.live, "extra.md"), "by hand too\n")
        put(os.path.join(self.source, "roles", "extra.md"), "---\nname: extra\ndescription: d\n---\nDo it.\n")
        with open(os.path.join(self.source, "roster.tsv"), "a", encoding="utf-8") as f:
            f.write("extra\tExtra\textra\treviewer\n")
        self.edit("reviewer.md", "More.\n")
        self.assertEqual(self.cmd("install", "--target", other, "--apply")[0], 0)
        self.assertIn("update: reviewer.md", self.cmd("check", "--target", self.live)[1])      # not "changed outside the source"
        code, out = run("rollback", saved)
        self.assertEqual((code, self.bytes()), (0, {"writer.md": b"by hand\n", "extra.md": b"by hand too\n"}))
        self.assertIn("kept extra.md", out)
        self.assertEqual(self.cmd("check", "--target", other)[0], 0)

    def test_a_cut_off_install_stops_only_its_own_target(self):
        self.install()
        put(ar.Target(self.live).pending_file, '{"backup": "x", "files": {}}')
        self.assertEqual(self.check(), 1)
        self.assertEqual(self.cmd("install", "--target", os.path.join(self.d, "live", "agents-b"), "--apply")[0], 0)

    def test_a_rollback_that_stops_half_way_says_so_and_can_be_repeated(self):
        old = {f: b"mine\n" for f in ("reviewer.md", "writer.md")}
        for f in old:
            put(os.path.join(self.live, f), "mine\n")
        saved, real_write, real_aside = self.backup_in(self.install("--accept", ar.digest("mine\n"))[1]), ar.write, ar.set_aside

        def held(real_one):
            def step(path, *more):
                if path == os.path.join(self.live, name):
                    raise PermissionError(13, "in use")
                real_one(path, *more)
            return step

        for name in ("writer.md", "web-operator.md"):             # one to restore, one to move out
            with mock.patch.object(ar, "write", held(real_write)), mock.patch.object(ar, "set_aside", held(real_aside)):
                code, out = run("rollback", saved)
            self.assertEqual(code, 2)
            self.assertNotEqual(self.bytes(), old)
            self.assertIn("in use", out)
            self.assertIn("partly done", out)
            self.assertEqual(self.backup_in(out), saved)
        self.assertEqual(run("rollback", saved)[0], 0)
        self.assertEqual(self.bytes(), old)

    def test_a_damaged_backup_is_refused(self):
        saved = self.backup_in(self.install()[1])
        self.edit("writer.md", "More.\n")
        saved = self.backup_in(self.install()[1])
        put(os.path.join(saved, "files", "writer.md"), "damaged\n")
        before = self.bytes()
        self.assertEqual((run("rollback", saved)[0], self.bytes()), (2, before))

    def test_a_deleted_role_and_a_retired_role_are_drift(self):
        self.install()
        os.remove(os.path.join(self.live, "writer.md"))
        self.assertIn("put back: writer.md", self.cmd("check", "--target", self.live)[1])
        self.install()
        os.remove(os.path.join(self.source, "roles", "writer.md"))
        path = os.path.join(self.source, "roster.tsv")
        put(path, "".join(x for x in ar.read(path).splitlines(True) if not x.startswith("writer")))
        code, out = self.cmd("check", "--target", self.live)
        self.assertEqual(code, 1)
        self.assertIn("no longer in the source: writer.md", out)

    def test_nothing_to_write_makes_no_backup(self):
        self.install()
        folder = os.path.join(self.d, "live", "agent-roster-state", "agents", "backups")
        n = len(os.listdir(folder))
        self.assertIn("nothing to write", self.install()[1])
        self.assertEqual(len(os.listdir(folder)), n)

    def test_a_tilde_is_the_home_folder_in_every_path(self):
        """Windows PowerShell 5.1, cmd and `--target=~/x` in bash hand it over as it is."""
        home, here = os.path.join(self.d, "home"), os.path.join(self.d, "here")
        shutil.copytree(self.source, os.path.join(home, "roster"))
        os.makedirs(here)
        env = dict(os.environ, HOME=home, USERPROFILE=home)

        def tool(*args):
            p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "agent_roster.py"), "--source", "~/roster"] + list(args),
                               cwd=here, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(p.returncode, 0, p.stdout)
            return p.stdout.decode()

        saved = self.backup_in(tool("install", "--target", "~/.claude/agents", "--apply"))
        self.assertTrue(os.path.isfile(os.path.join(home, ".claude", "agents", "writer.md")))
        tool("check", "--target=~/.claude/agents")
        log = json.loads(tool("settings", "--log", "~/log.jsonl"))["hooks"]["PreToolUse"][0]["hooks"][0]["args"][-1]
        self.assertEqual(log, os.path.join(home, "log.jsonl"))
        put(log, '{"ts": "2026-01-01T00:00:00Z", "role": "writer", "source": "named"}\n')
        tool("scorecard", "~/log.jsonl")
        tool("evaluate", "~/roster/labelled.tsv")
        tool("rollback", "~" + saved[len(home):])
        self.assertEqual(os.listdir(here), [])

    def test_check_of_a_folder_that_is_not_there_is_an_error(self):
        self.assertEqual(self.check(), 2)

    def test_a_role_in_another_encoding_is_left_alone(self):
        os.makedirs(self.live)
        with open(os.path.join(self.live, "old.md"), "wb") as f:
            f.write(b"caf\xe9\n")
        self.assertEqual((self.install()[0], self.check()), (0, 0))


class Hook(Base):
    def setUp(self):
        super().setUp()
        self.project = os.path.join(self.d, "project")
        self.live = os.path.join(self.project, ".claude", "agents")
        self.install()
        self.log = os.path.join(self.d, "logs", "launches.jsonl")
        entry = ar.settings(self.source, self.log)["hooks"]["PreToolUse"][0]["hooks"][0]
        self.command = [entry["command"]] + entry["args"]
        self.env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        self.env.update(HOME=self.d, USERPROFILE=self.d)

    def launch(self, data=None, command=None, **given):
        if data is None:
            data = json.dumps({"tool_name": "Agent", "session_id": "0a1b2c3d-9999", "cwd": self.project,
                               "tool_input": dict({"prompt": MARKER}, **given)}).encode()
        p = subprocess.run(command or self.command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.env, timeout=60)
        text = p.stdout.decode()
        return p.returncode, json.loads(text)["hookSpecificOutput"] if text else None

    def rows(self):
        with open(self.log, encoding="utf-8") as f:
            return [json.loads(x) for x in f]

    def test_a_generic_launch_gets_the_best_role_and_no_permission_decision(self):
        code, out = self.launch(description="Fix the login test " + MARKER)
        self.assertEqual((code, sorted(out)), (0, ["additionalContext", "hookEventName"]))
        self.assertIn("Best fit by its description: systems-engineer", out["additionalContext"])
        self.assertIn("separate reviewer", out["additionalContext"])
        self.assertEqual(self.rows()[0]["suggested"][0], "systems-engineer")

    def test_named_and_helper_launches_are_logged_without_advice(self):
        for kind, role, source in (("writer", "writer", "named"), ("Explore", "explore", "builtin"), (MARKER, "other", "named")):
            self.assertEqual(self.launch(description="Fix the test", subagent_type=kind), (0, None))
            self.assertEqual([self.rows()[-1][k] for k in ("role", "source")], [role, source])

    def test_the_log_never_holds_free_text(self):
        self.launch(description=MARKER, subagent_type=MARKER, model=MARKER, name=MARKER)
        self.launch(description="Fix the test " + MARKER)
        self.launch(json.dumps({"tool_name": "Agent", "session_id": MARKER, "tool_input": {}}).encode())
        self.assertNotIn("zebra", json.dumps(self.rows()))

    def test_only_installed_roles_are_suggested(self):
        os.remove(os.path.join(self.live, "systems-engineer.md"))
        self.assertNotIn("Best fit", self.launch(description="Fix the login bug")[1]["additionalContext"])

    def test_roles_are_found_in_another_settings_folder(self):
        """With CLAUDE_CONFIG_DIR set, 2.1.265 reads the roles there and not those in ~/.claude."""
        os.rename(self.live, os.path.join(self.d, "agents"))
        self.assertIsNone(self.launch(description="Fix the login test")[1])
        self.env["CLAUDE_CONFIG_DIR"] = self.d
        self.assertIn("Best fit", self.launch(description="Fix the login test")[1]["additionalContext"])
        shutil.copytree(os.path.join(self.d, "agents"), os.path.join(self.d, ".claude", "agents"))
        self.env["CLAUDE_CONFIG_DIR"] = os.path.join(self.d, "empty")
        self.assertIsNone(self.launch(description="Fix the login test")[1])

    def test_roles_of_the_project_are_found_from_a_folder_below_it(self):
        os.makedirs(os.path.join(self.project, ".git"))
        put(os.path.join(self.d, "project", "a", "b", "x"), "")
        top, self.project = self.project, os.path.join(self.project, "a", "b")
        self.assertIn("Best fit", self.launch(description="Fix the login test")[1]["additionalContext"])
        os.makedirs(os.path.join(top, "a", ".git"))                      # another repository: its parents do not count
        self.assertIsNone(self.launch(description="Fix the login test")[1])

    def test_bad_input_never_blocks(self):
        for data in (b"", b"{", b"[1]", b"\xff\xfe\x00", b'{"tool_name": "Agent", "tool_input": 5}', b'{"tool_name": "Agent", "cwd": 7}',
                     b'{"tool_name": "Bash", "tool_input": {"command": "ls"}}', b"[" * 200000):
            self.assertEqual(self.launch(data)[0], 0, data[:40])

    def test_a_missing_or_damaged_roster_never_blocks_and_is_still_logged(self):
        for text in ("", "junk", None):
            path = os.path.join(self.source, "roster.tsv")
            os.remove(path) if text is None else put(path, text)
            self.assertEqual(self.launch(description="Fix the test"), (0, None))
        self.assertEqual(len(self.rows()), 3)

    def test_a_missing_script_does_not_block(self):
        """`python missing.py` exits 2, and exit 2 blocks the launch. The starter in the settings entry exits 0."""
        gone = [os.path.join(self.d, "gone") if x == HERE else x for x in self.command]
        self.assertNotEqual(gone, self.command)
        self.assertEqual(self.launch(command=gone, description="Fix the test"), (0, None))
        self.assertEqual(self.launch(command=[sys.executable, os.path.join(self.d, "gone", "launch_hook.py")])[0], 2)

    def test_a_log_that_cannot_be_written_does_not_stop_the_advice(self):
        os.makedirs(self.log)
        code, out = self.launch(description="Fix the login test")
        self.assertEqual(code, 0)
        self.assertIn("systems-engineer", out["additionalContext"])

    def test_launches_at_the_same_moment_lose_no_row(self):
        data = json.dumps({"tool_name": "Agent", "tool_input": {"subagent_type": "Explore"}}).encode()
        many = [subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env=self.env) for _ in range(8)]
        for p in many:
            p.stdin.write(data)
            p.stdin.close()
        self.assertEqual([p.wait() for p in many], [0] * 8)
        self.assertEqual(len(self.rows()), 8)

    def test_network_folders_are_not_listed_on_windows(self):
        with mock.patch.object(lh.os, "name", "nt"), mock.patch.object(lh.os.path, "isabs", lambda p: True), \
                mock.patch.object(lh.os.path, "splitdrive", lambda p: ("//server/share", "/x") if p.startswith("//") else ("c:", p)):
            self.assertFalse(lh.on_this_machine("//server/share/x"))
        self.assertFalse(lh.on_this_machine(None))
        self.assertTrue(lh.on_this_machine(self.d))


class Measuring(Base):
    def test_scorecard(self):
        row = '{"ts": "2026-01-0%s", "session": "%s", "role": "%s", "source": "%s"}'
        log = os.path.join(self.d, "log.jsonl")
        put(log, "\n".join([row % x for x in (("1T10:00:00Z", "a", "writer", "named"), ("1T11:00:00Z", "a", "reviewer", "named"),
                                              ("1T12:00:00Z", "a", "writer", "named"), ("1T12:00:00Z", "b", "", "none"),
                                              ("2T10:00:00Z", "b", "explore", "builtin"))] + ["broken {", ""]))
        code, out = self.cmd("scorecard", log)
        lines = [x.split("\t") for x in out.splitlines()]
        self.assertEqual(code, 0)
        self.assertIn(["2026-01-01", "4", "1", "25.0"], lines)
        self.assertIn(["writer", "2", "40.0"], lines)
        self.assertIn(["(generic)", "1", "20.0"], lines)
        self.assertIn(["launches of roles that have a separate reviewer: 2"], lines)
        self.assertIn(["launches of reviewers: 1"], lines)
        self.assertIn(["never launched: systems-engineer, web-operator, data-analyst"], lines)
        self.assertIn(["lines that could not be read: 1"], lines)

    def test_a_reviewer_who_is_reviewed_by_another_role_has_a_separate_reviewer(self):
        roster = [{"role": r, "reviewer": by} for r, by in (("writer", "reviewer"), ("reviewer", "senior"), ("senior", "senior"))]
        log = ['{"ts": "2026-01-01T10:00:00Z", "role": "%s", "source": "named"}' % r for r in ("writer", "reviewer", "senior")]
        out = ar.scorecard(log, roster)[0]
        self.assertIn(["launches of roles that have a separate reviewer: 2"], out)
        self.assertIn(["launches of reviewers: 2"], out)

    def test_an_unreadable_log_is_an_error_not_a_zero(self):
        put(os.path.join(self.d, "log"), "nothing\n")
        self.assertEqual(self.cmd("scorecard", os.path.join(self.d, "log"))[0], 2)

    def test_evaluate_reports_the_baseline_and_keeps_the_held_out_rows_shut(self):
        path = os.path.join(self.source, "labelled.tsv")
        code, out = self.cmd("evaluate", path)
        self.assertEqual(code, 0)
        self.assertIn("first suggestion:  20 of 24 (83%)", out)
        self.assertIn("most common role: 6 of 24 (25%)", out)
        self.assertEqual(self.cmd("evaluate", path, "--part", "hold", "--errors")[0], 2)
        self.assertEqual(ar.part_of("Wave 1: Fix it!"), ar.part_of("wave 22 fix it"))

    def test_evaluate_needs_labels(self):
        path = os.path.join(self.d, "x.tsv")
        put(path, "description\trole\nFix it\t\n")
        self.assertEqual(self.cmd("evaluate", path)[0], 2)


if __name__ == "__main__":
    unittest.main()
