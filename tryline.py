#!/usr/bin/env python3
"""Which line in CLAUDE.md makes Claude call your MCP server? Which description makes it use your skill?
Runs your tasks with each candidate and counts.

  python3 tryline.py --repo ~/shop --server context7 --tasks tasks.txt --lines lines.txt
  python3 tryline.py --repo ~/shop --skill ~/shop/.claude/skills/our-rules --tasks tasks.txt --lines descriptions.txt

tasks.txt   one task per line, written the way a person would ask. Do not mention the server or the skill.
lines.txt   one candidate per line. With --server it is a line for CLAUDE.md, and the first count is without any line.
            With --skill it is a description for SKILL.md, and the first count is with the one the skill has now.
checks.txt  optional, with --checks: one shell command for each line of tasks.txt, in the same order. It runs in the copy after
            the session, and the run passed if it exits with 0. It tells whether Claude did what the line or the skill asks.
Keep them all, and the file of --out, outside the repository, or Claude finds them in the copies.

Each run copies the repository to a temporary folder, adds the line to the end of its CLAUDE.md, or the skill with that
description to its .claude/skills, gives Claude one task with claude -p and looks at which tools it called. This script writes
only to the copies, but Claude runs as you: Bash reaches beyond the copy (pip install, git, the network), and every tool of the
server is allowed. Test a server that can write, such as a database, an issue tracker or a memory, against a test account. Your
~/.claude/CLAUDE.md, hooks, skills, plugins and MCP servers apply to every run, the one without a line included.

The server has to load in a new folder: add it with claude mcp add --scope user, or pass its JSON with --mcp-config.
It takes tasks x (lines + 1) x runs sessions on your Claude account.

Python 3.8 or later, no dependency. MIT license, https://github.com/ValorBrain/agent-reads
"""
import argparse
import concurrent.futures
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HEAVY = shutil.ignore_patterns("node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next")


def left_out(folder, names):
    """Heavy folders, and the .git file of a worktree or submodule, which points back to the original repository."""
    return set(HEAVY(folder, names)) | {name for name in names if name == ".git" and os.path.isfile(os.path.join(folder, name))}


def listed(path):
    lines = [line.strip() for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def events(output):
    for row in output.splitlines():
        try:
            event = json.loads(row)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def is_server(name, server):
    """The server by itself, or inside a plugin: plugin_<plugin>_<server> in tool names, plugin:<plugin>:<server> in the list."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", name) == server or re.sub(r"[^A-Za-z0-9_-]", "_", name).endswith("_" + server)


def described(text, description):
    """A SKILL.md with another description. A long one goes on in indented lines, and those leave with it."""
    front, body = re.match(r"---[ \t]*\n(.*?\n)---[ \t]*\n(.*)", text, re.S).groups()
    front = re.sub(r"(?m)^description[ \t]*:.*\n(?:(?:[ \t].*)?\n)*", "", front)
    return "---\ndescription: %s\n%s---\n%s" % (json.dumps(description, ensure_ascii=False), front, body)


def calls(output, server, skill=None):
    """The server's tools that Claude called, in order, subagents included, and how many answered with an error.
    With a skill, the times that Claude used it."""
    names, waiting, failed = [], set(), 0
    for event in events(output):
        message = event.get("message")   # some events carry a plain text here
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            parts = str(block.get("name")).split("__")
            if skill:
                wanted = block.get("name") == "Skill" and (block.get("input") or {}).get("skill") == skill
            else:
                wanted = len(parts) >= 3 and parts[0] == "mcp" and is_server(parts[1], server)
            if block.get("type") == "tool_use" and wanted:
                names.append(skill or parts[-1])
                waiting.add(block.get("id"))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in waiting and block.get("is_error"):
                failed += 1
    return names, failed


def model_of(output):
    """The model the session ran on. It changes the result, and without --model it is whatever your settings say."""
    return next((str(event["model"]) for event in events(output) if event.get("type") == "system" and event.get("model")), "")


def problem(output, server, skill=None):
    """Why a session cannot count: the server or the skill did not load, or the session ended in an error."""
    for event in events(output):
        if skill and event.get("type") == "system" and event.get("subtype") == "init":
            if skill not in (event.get("slash_commands") or []):
                return "the skill %s did not load in the copy of the repository" % skill
        elif event.get("type") == "system" and event.get("subtype") == "init":
            found = [entry.get("status") for entry in event.get("mcp_servers") or [] if isinstance(entry, dict) and is_server(str(entry.get("name")), server)]
            if not found:
                return "%s did not load in the copy of the repository (see --mcp-config)" % server
            if not {"connected", "pending"} & set(found):
                return "%s was %s in the session" % (server, found[0])
        if event.get("type") == "result" and event.get("is_error"):
            return "the session ended in an error: %s" % str(event.get("result"))[-200:]
    return ""


def own(text):
    """The description that a SKILL.md has now, as written, or nothing when it has none."""
    front = re.match(r"---[ \t]*\n(.*?\n)---", text, re.S)
    found = front and re.search(r"(?m)^description[ \t]*:(.*\n(?:(?:[ \t].*)?\n)*)", front.group(1))
    return re.sub(r"^\s*[>|][+-]?[ \t]*\n", "", found.group(1)) if found else ""


def listing(output, skill, description):
    """What the list of skills that Claude got had for this one: its description, the start of it, other text or only the name.
    Claude Code keeps that list in the log of the session."""
    plain = lambda text: re.sub(r"[\s\\\"']+", " ", html.unescape(text)).strip()
    session = next((str(event["session_id"]) for event in events(output) if event.get("session_id")), "")
    home = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude")
    for log in home.glob("projects/*/%s.jsonl" % session) if session else []:
        for event in events(log.read_text(encoding="utf-8")):
            sent = event.get("attachment")
            for entry in str(sent.get("content")).splitlines() if isinstance(sent, dict) and sent.get("type") == "skill_listing" else []:
                found = re.match(r"- %s(?: \([^)]*\))?(?:: (.*))?$" % re.escape(skill), entry)
                if found and not found.group(1):
                    return "name only"
                if found:
                    got, wanted = plain(found.group(1)), plain(description)
                    if got.endswith("\u2026") and wanted.startswith(got[:-1].strip()):
                        return "cut"
                    return "description" if got[:40] == wanted[:40] or not wanted else "other text"
    return ""


def one(args, line, task, run, check=""):
    folder = pathlib.Path(tempfile.mkdtemp(prefix="tryline-"))
    copy = folder / "repo"
    try:
        shutil.copytree(str(args.repo), str(copy), ignore=left_out, symlinks=True)
        rules = copy / "CLAUDE.md"
        if rules.is_symlink():  # a file of its own, so that nothing is written through the link
            text = (args.repo / "CLAUDE.md").read_text(encoding="utf-8") if (args.repo / "CLAUDE.md").exists() else ""
            rules.unlink()
            rules.write_text(text, encoding="utf-8")
        if args.skill:
            skill = copy / ".claude" / "skills" / args.skill.name
            shutil.rmtree(str(skill), ignore_errors=True)
            shutil.copytree(str(args.skill), str(skill), ignore=left_out)
            if line:
                text = (args.skill / "SKILL.md").read_text(encoding="utf-8")
                (skill / "SKILL.md").write_text(described(text, line), encoding="utf-8")
        elif line:
            with open(str(rules), "a", encoding="utf-8") as out:
                out.write("\n" + line + "\n")
        tools = ["Bash,Edit,Write,Read,Glob,Grep,ToolSearch,Skill"] + (["mcp__" + args.server] if args.server else []) + ([args.allow] if args.allow else [])
        command = [args.claude, "-p", task, "--output-format", "stream-json", "--verbose", "--allowedTools", ",".join(tools)]
        if args.model:
            command += ["--model", args.model]
        if args.mcp_config:
            command += ["--mcp-config", str(args.mcp_config.resolve()), "--strict-mcp-config"]
        try:
            done = subprocess.run(command, cwd=str(copy), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  universal_newlines=True, encoding="utf-8", timeout=args.timeout)
            output = done.stdout
            error = problem(output, args.server, args.skill and args.skill.name) or ("" if done.returncode == 0 else (done.stderr or output)[-300:] or "claude exited with %d" % done.returncode)
        except subprocess.TimeoutExpired:
            error, output = "timed out after %d s" % args.timeout, ""
        called, failed = calls(output, args.server, args.skill and args.skill.name)
        row = {"model": model_of(output), "line": line, "task": task, "run": run, "called": called, "failed_calls": failed}
        if args.skill:
            row["claude_got"] = listing(output, args.skill.name, line or own((args.skill / "SKILL.md").read_text(encoding="utf-8")))
        if check:
            row["passed"] = subprocess.run(check, shell=True, cwd=str(copy), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
        if error:
            row["error"] = error
        return row
    finally:
        shutil.rmtree(str(folder), ignore_errors=True)


def table(rows, lines, skill=False):
    checked = any("passed" in row for row in rows)
    text = ["| Description | Used it |" if skill else "| In CLAUDE.md | Called it |", "|---|---|"]
    if checked:
        text = [text[0] + " Passed the check |", text[1] + "---|"]
    for line in lines:
        mine = [row for row in rows if row["line"] == line and "error" not in row]
        text.append("| %s | %d of %d |" % (line.replace("|", "\\|") or ("(the one it has now)" if skill else "(no line)"), sum(bool(row["called"]) for row in mine), len(mine)))
        if checked:
            text[-1] += " %d of %d |" % (sum(row["passed"] for row in mine), len(mine))
    models = sorted({row["model"] for row in rows if row["model"]})
    text += ["", "Model: " + ", ".join(models)] if models else []
    full = "A full list of skills can cause it, or the settings: https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short"
    for got, what, why in (("name only", "only the name of the skill", full), ("cut", "the description cut short", full),
                           ("other text", "other text in place of the description", "Check the file with claude plugin validate.")):
        short = sum(row.get("claude_got") == got for row in rows if "error" not in row)
        text += ["", "In %d of the runs Claude got %s. %s" % (short, what, why)] if short else []
    unanswered = sum(row["called"] != [] and row["failed_calls"] == len(row["called"]) for row in rows if "error" not in row)
    text += ["", "In %d of the runs that called it, every call came back as an error, such as a rate limit." % unanswered] if unanswered else []
    errors = [row["error"] for row in rows if "error" in row]
    return "\n".join(text + (["", "%d runs failed and are not counted. The first one: %s" % (len(errors), errors[0].strip())] if errors else []))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=pathlib.Path, required=True)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--server", help="the name of the MCP server in Claude Code, as /mcp shows it")
    what.add_argument("--skill", type=pathlib.Path, help="the folder of the skill, with its SKILL.md")
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--lines", required=True)
    parser.add_argument("--checks", help="one shell command for each task: did Claude do what it was told?")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--model", help="the model to test; by default, the one your settings choose")
    parser.add_argument("--mcp-config", type=pathlib.Path, help="use only the servers of this file, instead of the ones you have configured")
    parser.add_argument("--allow", default="", help="more tools to allow, separated by commas; for a server inside a plugin, mcp__plugin_<plugin>_<server>")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--out", help="also write one JSON row per run")
    args = parser.parse_args()
    lines, tasks = [""] + listed(args.lines), listed(args.tasks)
    checks = listed(args.checks) if args.checks else [""] * len(tasks)
    if len(checks) != len(tasks):
        parser.error("%s has %d commands and %s has %d tasks" % (args.checks, len(checks), args.tasks, len(tasks)))
    if args.server:
        args.server = re.sub(r"[^A-Za-z0-9_-]", "_", args.server)  # how Claude Code writes it in tool names
    if args.skill:
        args.skill = args.skill.resolve()
        personal = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude") / "skills" / args.skill.name
        if personal.exists():
            parser.error("Claude Code would use %s instead of the copy in the repository. Move it away while you test." % personal)
    args.claude = shutil.which("claude")
    if args.claude is None:
        sys.exit("claude is not on the PATH")
    jobs = [(line, task, run, check) for run in range(1, args.runs + 1) for task, check in zip(tasks, checks) for line in lines]
    print("%d sessions, %d at a time" % (len(jobs), args.parallel), file=sys.stderr)
    rows = []
    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        for done in concurrent.futures.as_completed([pool.submit(one, args, *job) for job in jobs]):
            row = done.result()
            rows.append(row)
            print("%d/%d %s" % (len(rows), len(jobs), "failed: " + row["error"].strip() if "error" in row else "called " + ", ".join(row["called"]) if row["called"] else "did not call it"), file=sys.stderr)
            if args.out:
                with open(args.out, "a", encoding="utf-8") as out:
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(table(rows, lines, bool(args.skill)))


if __name__ == "__main__":
    main()
