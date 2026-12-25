import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest

import tryline

HERE = pathlib.Path(__file__).resolve().parent


def call(name, id="1"):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": id, "name": name, "input": {}}]}})


def answer(id, error):
    return json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": id, "is_error": error, "content": "x"}]}})


def start(*servers):
    return json.dumps({"type": "system", "subtype": "init", "mcp_servers": [{"name": name, "status": status} for name, status in servers]})


# A claude that calls the server only when CLAUDE.md orders it, writes in its folder, commits if there is a .git, and
# breaks in the ways the real one does.
FAKE = '''#!%s
import json, os, pathlib, subprocess, sys
task = sys.argv[2]
if "no login" in task:
    sys.stderr.write("please log in"); sys.exit(1)
print(json.dumps({"type": "system", "subtype": "hook_started"}))
status = "needs-auth" if "sign in" in task else "connected"
skill = pathlib.Path(".claude/skills/house-rules/SKILL.md"); rule = skill.read_text() if skill.is_file() else ""
log = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR", "none"), "projects", "copy", "%%s.jsonl" %% os.getpid())
if rule and "full list" in task:
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps({"type": "attachment", "attachment": {"type": "skill_listing", "content": "- house-rules-old: Another.\\n- house-rules" + (": REQUI\u2026" if "REQUIRED" in rule else "")}}))
if rule and "broken file" in task:
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps({"type": "attachment", "attachment": {"type": "skill_listing", "content": "- house-rules: " + ("REQUIRED before every task." if "REQUIRED" in rule else "Wash up.")}}))
print(json.dumps({"type": "system", "subtype": "init", "session_id": str(os.getpid()), "model": "claude-test-1", "mcp_servers": [] if "missing" in task else [{"name": "my.docs", "status": status}],
                  "slash_commands": ["compact"] + (["house-rules"] if rule and "missing" not in task else [])}))
if "REQUIRED" in rule.split("---")[1:2][0] if rule else False:
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "house-rules"}}]}}))
    pathlib.Path("followed.txt").write_text("x")
rules = pathlib.Path("CLAUDE.md"); text = rules.read_text() if rules.is_file() else ""
pathlib.Path("made-by-claude.txt").write_text("x")
if os.path.exists(".git"):
    subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qam", "made in the copy", "--allow-empty"])
if "look it up in docs" in text:
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__my_docs__search", "input": {}}]}}))
print(json.dumps({"type": "result", "is_error": "limit" in task, "result": "usage limit reached" if "limit" in task else "done"}))
'''


class Reading(unittest.TestCase):
    def test_a_description_is_replaced_whole_and_nothing_else_changes(self):
        for old in ("description: One line.\n", "description: >-\n  Folded over\n\n  some lines.\n", 'description: "Quoted: yes"\n', "description:\n  Below the key.\n", ""):
            text = "---\nname: x\n" + old + "allowed-tools: Read\n---\n\n# X\n\ndescription: not this one\n"
            self.assertEqual(tryline.described(text, 'Say "a: b"'), '---\ndescription: "Say \\"a: b\\""\nname: x\nallowed-tools: Read\n---\n\n# X\n\ndescription: not this one\n')

    def test_counts_the_skill_and_no_other(self):
        use = lambda name: json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": "Skill", "input": {"skill": name}}]}})
        self.assertEqual(tryline.calls("\n".join([use("house-rules"), use("other"), call("Bash"), call("mcp__house-rules__x")]), None, "house-rules"), (["house-rules"], 0))

    def test_counts_the_server_however_it_was_installed_and_no_other(self):
        output = "\n".join([call("mcp__docs__search"), call("mcp__plugin_docs-tools_docs__read"), call("mcp__other__search"), call("Bash"), "not json", '{"message": null}', '{"type": "system", "message": "retrying"}', "[]"])
        self.assertEqual(tryline.calls(output, "docs"), (["search", "read"], 0))

    def test_a_call_that_the_server_refused_is_a_call_and_is_reported(self):
        output = "\n".join([call("mcp__docs__search", "a"), answer("a", True), call("Bash", "b"), answer("b", True), call("mcp__docs__read", "c"), answer("c", False)])
        self.assertEqual(tryline.calls(output, "docs"), (["search", "read"], 1))
        row = {"model": "m", "line": "", "task": "t", "run": 1, "called": ["search"], "failed_calls": 1}
        table = tryline.table([row, dict(row, failed_calls=0), dict(row, called=[], failed_calls=0)], [""])
        self.assertIn("| (no line) | 2 of 3 |", table)
        self.assertIn("In 1 of the runs that called it, every call came back as an error", table)

    def test_a_session_without_the_server_does_not_count(self):
        self.assertEqual(tryline.problem(start(("other", "failed"), ("docs", "connected")), "docs"), "")
        self.assertEqual(tryline.problem(start(("plugin:docs-tools:docs", "pending")), "docs"), "")
        self.assertIn("did not load", tryline.problem(start(("other", "connected")), "docs"))
        self.assertIn("was failed", tryline.problem(start(("docs", "failed")), "docs"))


@unittest.skipIf(os.name == "nt", "the stand-in for claude is a Unix script")
class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / "bin").mkdir()
        fake = self.root / "bin" / "claude"
        fake.write_text(FAKE % sys.executable)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "CLAUDE.md").write_text("# shop\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, tasks, lines, repo=None):
        (self.root / "tasks.txt").write_text(tasks)
        (self.root / "lines.txt").write_text(lines)
        env = dict(os.environ, PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"])
        done = subprocess.run([sys.executable, str(HERE / "tryline.py"), "--repo", str(repo or self.repo), "--server", "my.docs", "--tasks", str(self.root / "tasks.txt"),
                               "--lines", str(self.root / "lines.txt"), "--runs", "2", "--out", str(self.root / "out.jsonl")],
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_counts_each_line_against_no_line_and_leaves_the_repository_alone(self):
        table = self.run_it("Add a field\n\n# not a task\nWrite a script\n", "Before you write code, look it up in docs.\nUse docs if you need to.\n")
        self.assertIn("| (no line) | 0 of 4 |", table)
        self.assertIn("| Before you write code, look it up in docs. | 4 of 4 |", table)
        self.assertIn("| Use docs if you need to. | 0 of 4 |", table)
        self.assertNotIn("failed", table)
        self.assertIn("Model: claude-test-1", table)
        self.assertEqual((self.repo / "CLAUDE.md").read_text(), "# shop\n")
        self.assertEqual(sorted(p.name for p in self.repo.iterdir()), ["CLAUDE.md"])
        self.assertEqual(len((self.root / "out.jsonl").read_text().splitlines()), 12)

    def run_skill(self, tasks, checks=None, home=None):
        skill = self.root / "house-rules"
        skill.mkdir(exist_ok=True)
        (skill / "SKILL.md").write_text("---\nname: house-rules\ndescription: The rules of the house.\n---\n\nWash up.\n")
        (self.root / "tasks.txt").write_text(tasks)
        (self.root / "lines.txt").write_text("REQUIRED before every task.\n")
        command = [sys.executable, str(HERE / "tryline.py"), "--repo", str(self.repo), "--skill", str(skill), "--tasks", str(self.root / "tasks.txt"), "--lines", str(self.root / "lines.txt"), "--runs", "2"]
        if checks:
            (self.root / "checks.txt").write_text(checks)
            command += ["--checks", str(self.root / "checks.txt")]
        env = dict(os.environ, PATH=str(self.root / "bin") + os.pathsep + os.environ["PATH"], CLAUDE_CONFIG_DIR=str(home or self.root / "home"))
        return subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)

    def test_counts_each_description_of_a_skill_and_checks_what_was_done(self):
        done = self.run_skill("Add a field\nWrite a script\n", "test -f followed.txt\nfalse\n")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("| Description | Used it | Passed the check |", done.stdout)
        self.assertIn("| (the one it has now) | 0 of 4 | 0 of 4 |", done.stdout)
        self.assertIn("| REQUIRED before every task. | 4 of 4 | 2 of 4 |", done.stdout)
        self.assertEqual(sorted(p.name for p in self.repo.iterdir()), ["CLAUDE.md"])
        self.assertIn("The rules of the house.", (self.root / "house-rules" / "SKILL.md").read_text())

    def test_says_when_the_description_did_not_reach_claude(self):
        table = self.run_skill("Add a field with a full list\nAdd another\n").stdout
        self.assertIn("In 2 of the runs Claude got only the name of the skill", table)
        self.assertIn("In 2 of the runs Claude got the description cut short", table)
        self.assertNotIn("Claude got", self.run_skill("Add a field\n", home=self.root / "empty").stdout)
        self.assertIn("In 2 of the runs Claude got other text in place of the description", self.run_skill("Fix the broken file\n").stdout)

    def test_finds_the_description_that_the_file_has_now(self):
        for old in ("description: Wash up: now.\n", "description: >-\n  Wash up:\n  now.\n", 'description: "Wash up: now."\n', "description:\n  Wash up: now.\n"):
            self.assertEqual(" ".join(tryline.own("---\nname: x\n" + old + "allowed-tools: Read\n---\n\n# X\n").split()).strip('"'), "Wash up: now.")
        self.assertEqual(tryline.own("# No frontmatter\n\ndescription: no\n"), "")

    def test_a_skill_that_did_not_load_is_reported_and_not_counted(self):
        table = self.run_skill("Add a field\nmissing\n").stdout
        self.assertIn("| REQUIRED before every task. | 2 of 2 |", table)
        self.assertIn("the skill house-rules did not load", table)

    def test_stops_when_a_personal_skill_would_win_or_the_checks_do_not_match(self):
        (self.root / "home" / "skills" / "house-rules").mkdir(parents=True)
        self.assertIn("Move it away while you test", self.run_skill("Add a field\n").stderr)
        self.assertIn("has 1 commands and", self.run_skill("Add a field\nWrite a script\n", "true\n", home=self.root / "empty").stderr)

    def test_sessions_that_could_not_call_it_are_reported_and_not_counted_as_a_miss(self):
        for broken, reason in (("no login", "please log in"), ("sign in first", "was needs-auth"), ("missing", "did not load"), ("over the limit", "usage limit reached")):
            table = self.run_it("Add a field\n" + broken + "\n", "look it up in docs\n")
            self.assertIn("| look it up in docs | 2 of 2 |", table, broken)
            self.assertIn("4 runs failed and are not counted.", table, broken)
            self.assertIn(reason, table, broken)

    def test_does_not_write_through_a_linked_claude_md(self):
        shared = self.root / "AGENTS.md"
        shared.write_text("# shared rules\n")
        (self.repo / "CLAUDE.md").unlink()
        (self.repo / "CLAUDE.md").symlink_to(shared)
        table = self.run_it("Add a field\n", "look it up in docs\n")
        self.assertIn("| (no line) | 0 of 2 |", table)
        self.assertIn("| look it up in docs | 2 of 2 |", table)
        self.assertEqual(shared.read_text(), "# shared rules\n")

    def test_a_commit_in_the_copy_of_a_worktree_does_not_reach_the_repository(self):
        def git(*command, cwd=self.repo):
            return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", *command], cwd=str(cwd), check=True, stdout=subprocess.PIPE, universal_newlines=True).stdout
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "start")
        worktree = self.root / "worktree"
        git("worktree", "add", "-q", "-b", "side", str(worktree))
        before = git("rev-parse", "side")
        self.run_it("Add a field\n", "look it up in docs\n", repo=worktree)
        self.assertEqual(git("rev-parse", "side"), before)


if __name__ == "__main__":
    unittest.main()
