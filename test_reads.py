import json
import os
import subprocess
import sys
import tempfile
import unittest

import reads

ME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reads.py")


def tool(name, **given):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": given}]}}


class Count(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        for skill in ("deploy", "review", "dusty"):
            self.write(f"skills/{skill}/SKILL.md", "---\nname: x\n---\n")
        self.note = self.write("projects/app/memory/refunds.md", "Refunds go to a queue.")
        self.other = self.write("projects/app/memory/unread.md", "Nobody comes back here.")
        self.write("projects/app/memory/MEMORY.md", "index")
        self.listing = {"type": "attachment", "attachment": {"type": "skill_listing", "names": ["deploy", "review", "dusty", "ships-with-claude", "anthropic-skills:pdf"]}}

    def write(self, path, content):
        path = os.path.join(self.home, *path.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def log(self, name, *records):
        self.write(f"projects/app/{name}.jsonl", "".join(json.dumps(r) + "\n" for r in records) + "{broken\n")

    def test_a_skill_counts_when_claude_calls_it_or_you_type_it(self):
        self.log("a", self.listing, tool("Skill", skill="deploy"), {"type": "user", "message": {"content": "<command-name>/review</command-name>"}})
        k = reads.measure(self.home, 30)["skills"]
        self.assertEqual((k["installed_and_offered"], k["chosen_by_claude"], k["typed_by_you"], k["never_used_names"]), (3, 1, 1, ["dusty"]))

    def test_a_command_that_only_moves_a_skill_does_not_count(self):
        self.log("a", self.listing, tool("Bash", command="git add .claude/skills/deploy/SKILL.md"))
        self.assertEqual(reads.measure(self.home, 30)["skills"]["used"], 0)
        self.log("b", tool("Bash", command="cd repo && cat .claude/skills/deploy/SKILL.md | head -40"))
        self.assertEqual(reads.measure(self.home, 30)["skills"]["used"], 1)

    def test_a_plugin_skill_counts_without_its_file_and_a_command_counts_with_it(self):
        self.write("commands/release.md", "Ship it.")
        self.log("a", {"type": "attachment", "attachment": {"type": "skill_listing", "names": ["ads:brief", "release"]}}, tool("Skill", skill="ads:brief"))
        k = reads.measure(self.home, 30)["skills"]
        self.assertEqual((k["installed_and_offered"], k["used"], k["never_used_names"]), (2, 1, ["release"]))

    def test_a_session_where_most_skills_arrive_without_a_description_is_counted(self):
        listing = lambda text: {"type": "attachment", "attachment": {"type": "skill_listing", "names": ["deploy", "review", "dusty", "ships-with-claude"], "content": text}}
        self.log("a", listing("- deploy: Ship: it.\n- review (code-review): Look.\n- dusty\n- ships-with-claude: Always here."))
        self.log("b", listing("- deploy: Ship it.\n- review\n- dusty\n- ships-with-claude: Always here."))
        self.log("c", self.listing)   # an older log, with the names and no text
        k = reads.measure(self.home, 30)["skills"]
        self.assertEqual((k["sessions_with_a_list"], k["sessions_where_most_were_only_a_name"]), (2, 1))

    def test_one_skill_shows_what_each_model_got(self):
        def session(name, model, text, *more):
            listing = {"type": "attachment", "timestamp": "2026-12-25T10:00:0" + name, "attachment": {"type": "skill_listing", "names": ["deploy", "ads:brief"], "content": text}}
            self.log(name, listing, {"type": "assistant", "message": {"model": "<synthetic>", "content": []}}, {"type": "assistant", "message": {"model": model, "content": [{"type": "text", "text": "ok"}]}}, *more)
        session("1", "claude-haiku-4-5-20251001", "- deploy\n- ads:brief: Write a brief.\n")
        session("2", "claude-sonnet-5-5", "- deploy: Ship it.\n- not a skill: a line of the description\n- ads:brief", tool("Skill", skill="deploy"))
        session("3", "claude-sonnet-5-5", "- ads:brief: Write a brief.")
        k = reads.one_skill(self.home, 30, "deploy")
        self.assertEqual(k["models"], {
            "claude-haiku-4-5": {"sessions": 1, "with_description": 0, "only_the_name": 1, "not_listed": 0, "used_by_claude": 0, "typed_by_you": 0},
            "claude-sonnet-5-5": {"sessions": 2, "with_description": 1, "only_the_name": 0, "not_listed": 1, "used_by_claude": 1, "typed_by_you": 0}})
        self.assertEqual((k["last_list"]["this_skill"], k["last_list"]["longest"]), ("not_listed", {"ads:brief": 27}))
        out = subprocess.run([sys.executable, ME, "--home", self.home, "--skill", "deploy"], capture_output=True, encoding="utf-8", check=True).stdout
        self.assertIn("claude-haiku-4-5: 1 session, 0 with its description, 1 with only its name.", out)
        self.assertIn("1 without it", out)

    def test_a_skill_read_by_a_subagent_counts(self):
        self.log("a", self.listing)
        self.log("a/subagents/agent-1", tool("Read", file_path="C:\\Users\\me\\.claude\\skills\\dusty\\SKILL.md"))
        m = reads.measure(self.home, 30)
        self.assertEqual((m["sessions"], m["skills"]["never_used_names"]), (1, ["deploy", "review"]))

    def test_a_note_counts_only_when_another_session_opens_it(self):
        self.log("a", tool("Write", file_path=self.note), tool("Read", file_path=self.note), tool("Write", file_path=self.other), tool("Read", file_path=self.other))
        self.assertEqual(reads.measure(self.home, 30)["memory_notes"], {"files": 2, "opened_in_another_session": 0})
        self.log("b", tool("Bash", command="git add memory/refunds.md && cat docs/unread.md; grep -l queue memory/*.md"))
        self.assertEqual(reads.measure(self.home, 30)["memory_notes"]["opened_in_another_session"], 0)
        self.log("c", tool("Bash", command="cd ~/.claude/projects/app/memory && head -20 'refunds.md'"))
        self.log("d", tool("Read", file_path=self.other), tool("Edit", file_path=self.other), tool("Write", file_path=self.other))
        self.assertEqual(reads.measure(self.home, 30)["memory_notes"]["opened_in_another_session"], 2)

    def test_a_memory_tool_counts_once_per_session_and_scripts_can_be_left_out(self):
        offered = {"type": "attachment", "attachment": {"type": "deferred_tools_delta", "addedNames": ["mcp__notes__memory_search", "mcp__github__get_issue"]}}
        self.log("a", offered, tool("mcp__notes__memory_search", query="x"), tool("mcp__notes__memory_search", query="y"))
        self.log("b", dict(offered, entrypoint="sdk-cli"))
        self.assertEqual(reads.measure(self.home, 30)["memory_tools"], {"notes": {"sessions_with_it": 2, "sessions_that_called_it": 1}})
        mine = reads.measure(self.home, 30, mine_only=True)
        self.assertEqual((mine["sessions"], mine["counted"], mine["memory_tools"]["notes"]["sessions_with_it"]), (2, 1, 1))

    def test_a_memory_tool_loaded_up_front_has_no_share(self):
        self.log("a", tool("mcp__notes__memory_search", query="x"))
        self.assertEqual(reads.measure(self.home, 30)["memory_tools"], {"notes": {"sessions_with_it": None, "sessions_that_called_it": 1}})

    def test_the_command_prints_the_same_numbers_as_json(self):
        self.log("a", self.listing, tool("Skill", skill="deploy"))
        run = lambda *more: subprocess.run([sys.executable, ME, "--home", self.home, *more], capture_output=True, encoding="utf-8", check=True).stdout
        self.assertEqual(json.loads(run("--json"))["skills"]["never_used"], 2)
        self.assertIn("2 never ran (67%).", run())


if __name__ == "__main__":
    unittest.main()
