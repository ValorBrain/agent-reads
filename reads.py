#!/usr/bin/env python3
"""Does Claude open what you wrote for it? Counts it in the session logs already on this machine.

  python3 reads.py                 the last 30 days
  python3 reads.py --days 90
  python3 reads.py --mine          without the sessions started by claude -p or the SDK
  python3 reads.py --skill NAME    what Claude got about one skill, by model, and how often it was used
  python3 reads.py --json          the same numbers, for a script

It reads ~/.claude/projects (or $CLAUDE_CONFIG_DIR) and prints counts. No network, no dependency, and it never
prints the text of a prompt. Python 3.8 or later. MIT license, https://github.com/ValorBrain/agent-reads
"""
import argparse
import collections
import datetime
import glob
import itertools
import json
import os
import re
import sys
import time

MEMORY_TOOL = re.compile(r"memor|recall|remember|knowledge|brain|engram|honcho|mem0|zep|cognee", re.I)
SKILL_FILE = re.compile(r"[/\\]skills[/\\]([^/\\\s\"']+)[/\\]SKILL\.md")
TYPED = re.compile(r"<command-name>/?([\w:.-]+)</command-name>")
READS = re.compile(r"cat|sed|head|tail|less|more|bat|grep|rg|awk")


def records(path):
    """The records of one session log that matter here, with the noise skipped before it is parsed."""
    with open(path, encoding="utf-8", errors="replace") as log:
        first = True   # the first answer says which model it was
        for line in log:
            answer = first and '"assistant"' in line and '"<synthetic>"' not in line
            if answer or '"tool_use"' in line or '"attachment"' in line or '"user"' in line:
                first = first and not answer
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def tail(path):
    return "/".join(path.replace("\\", "/").split("/")[-3:])


def text_of(message):
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text") if isinstance(content, list) else ""


def listing(attachment):
    """The list of skills as Claude got it: for each name, the characters it took and whether a description came with it."""
    text, names = attachment.get("content") or "", attachment.get("names")
    starts = [m for m in re.finditer(r"^- ([\w:.-]+?)(?: \([^)\n]*\))?(:\s|\s*$)", text, re.M) if not names or m[1] in names]
    ends = [m.start() for m in starts[1:]] + [len(text)]
    return {m[1]: (end - m.start(), m[2].startswith(":")) for m, end in zip(starts, ends)}


class Session:
    def __init__(self):
        self.scripted, self.folders = False, set()
        self.model, self.got, self.when = "", {}, ""   # got: the list of skills in the session's own log, without the subagents
        self.offered, self.described, self.chosen, self.typed = set(), None, set(), set()   # described: None when the log has only names
        self.memory_servers, self.listed_servers, self.memory_calls = set(), set(), collections.Counter()
        self.first_touch, self.notes_in_shell = {}, set()   # what a session did first with each file: "read" or "write"


def scan(path):
    """One session: its own log and the logs of the subagents it started."""
    s = Session()
    for r in itertools.chain.from_iterable(map(records, [path, *glob.glob(os.path.join(glob.escape(path[:-6]), "subagents", "*.jsonl"))])):
        if r.get("entrypoint", "").startswith("sdk"):
            s.scripted = True
        if r.get("cwd"):
            s.folders.add(r["cwd"])
        a = r.get("attachment")
        if isinstance(a, dict):
            if a.get("type") == "skill_listing":
                got = listing(a)
                s.offered.update(a.get("names") or got)
                if a.get("content"):
                    s.described = (s.described or set()) | {name for name, (_, described) in got.items() if described}
                    if not r.get("isSidechain"):
                        s.got.update(got)
                        s.when = r.get("timestamp") or s.when
            for name in a.get("addedNames") or []:
                if a.get("type") == "deferred_tools_delta" and name.startswith("mcp__") and MEMORY_TOOL.search(name):
                    s.memory_servers.add(name.split("__")[1])
                    s.listed_servers.add(name.split("__")[1])
            continue
        message = r.get("message") or {}
        if r.get("type") == "assistant" and not r.get("isSidechain"):
            s.model = s.model or re.sub(r"-\d{8}$|^<synthetic>$", "", message.get("model") or "")
        if r.get("type") == "user":
            s.typed.update(TYPED.findall(text_of(message)[:400]))
        for b in message.get("content") if isinstance(message.get("content"), list) else []:
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            name, given = b.get("name", ""), b.get("input") or {}
            if name == "Skill":
                s.chosen.add(str(given.get("skill") or given.get("command") or ""))
            elif name.startswith("mcp__") and MEMORY_TOOL.search(name):
                s.memory_servers.add(name.split("__")[1])
                s.memory_calls[name.split("__")[1]] += 1
            elif name in ("Read", "Write"):
                target = str(given.get("file_path") or "")
                s.first_touch.setdefault(tail(target), name.lower())
                if name == "Read":
                    s.chosen.update(SKILL_FILE.findall(target))
            elif name == "Bash":
                for target in opened_in_shell(str(given.get("command") or "")):
                    s.chosen.update(SKILL_FILE.findall(target))
                    if "memory" in target.split("/")[:-1]:
                        s.notes_in_shell.add(target.split("/")[-1])
    return s


def yours(home, folders):
    """Names of the skills and commands with a file in your folder or in the projects worked on."""
    places = [home]
    for folder in folders:
        while True:
            places.append(os.path.join(folder, ".claude"))
            if folder == os.path.dirname(folder) or os.path.exists(os.path.join(folder, ".git")):
                break
            folder = os.path.dirname(folder)
    names = set()
    for place in dict.fromkeys(places):
        names.update(os.path.basename(os.path.dirname(f)).lower() for f in glob.glob(os.path.join(place, "skills", "*", "SKILL.md")))
        names.update(os.path.basename(f)[:-3].lower() for f in glob.glob(os.path.join(place, "commands", "**", "*.md"), recursive=True))
    return names


def opened_in_shell(command):
    """Paths of the Markdown files that a shell command prints or searches, one by one."""
    where = ""
    for part in re.split(r"&&|\|\||[;|\n]", command):
        words = [w.strip("'\"").replace("\\", "/") for w in part.split()]
        if words and words[0] == "cd":
            where = words[-1]
        elif words and READS.fullmatch(words[0]):
            for word in words[1:]:
                if word.endswith(".md") and "*" not in word:
                    yield word if re.match(r"/|~|\w:", word) else f"{where}/{word}"


def read_logs(home, days):
    since = time.time() - days * 86400
    logs = [p for p in glob.glob(os.path.join(home, "projects", "*", "*.jsonl")) if os.path.getmtime(p) >= since]
    sessions = []
    for i, path in enumerate(sorted(logs)):
        if sys.stderr.isatty():
            print(f"\r{i + 1} of {len(logs)} logs", end="", file=sys.stderr)
        sessions.append(scan(path))
    if sys.stderr.isatty():
        print("\r" + " " * 30 + "\r", end="", file=sys.stderr)
    return sessions


def measure(home, days, mine_only=False):
    sessions = read_logs(home, days)
    scripted = sum(s.scripted for s in sessions)
    everything = len(sessions)
    if mine_only:
        sessions = [s for s in sessions if not s.scripted]

    short = lambda name: name.split(":")[-1].lower()
    own = yours(home, {f for s in sessions for f in s.folders})
    # "plugin:skill" came from a plugin; without a prefix it is yours or one of those that ship with Claude Code
    offered = collections.Counter(n for s in sessions for n in s.offered if (":" in n and not n.startswith("anthropic-skills:")) or n.lower() in own)
    by_short = collections.defaultdict(set)
    for name in offered:
        by_short[short(name)].add(name)
    used = lambda kind: {n for s in sessions for u in getattr(s, kind) for n in ([u] if u in offered else by_short.get(short(u), ()))}
    chosen, typed = used("chosen"), used("typed")
    never = sorted((n for n in offered if n not in chosen | typed), key=lambda n: (-offered[n], n))

    listed = [(s.offered & set(offered), s.described) for s in sessions if s.described is not None and s.offered & set(offered)]
    bare = sum(2 * len(names - described) > len(names) for names, described in listed)   # sessions in which most arrived without a description

    notes = [p for p in glob.glob(os.path.join(home, "projects", "*", "memory", "**", "*.md"), recursive=True) if os.path.basename(p) != "MEMORY.md"]
    opened = 0
    for note in notes:
        for s in sessions:
            first = s.first_touch.get(tail(note))   # a session that starts by writing the note is the one that made it
            if first == "read" or first is None and os.path.basename(note) in s.notes_in_shell:
                opened += 1
                break

    servers = {}
    for name in sorted({n for s in sessions for n in s.memory_servers}):
        with_it = [s for s in sessions if name in s.memory_servers]
        servers[name] = {"sessions_with_it": len(with_it) if any(name in s.listed_servers for s in with_it) else None, "sessions_that_called_it": sum(s.memory_calls[name] > 0 for s in with_it)}
    return {
        "days": days, "until": datetime.date.today().isoformat(),
        "sessions": everything, "scripted": scripted, "counted": len(sessions),
        "skills": {"installed_and_offered": len(offered), "used": len(chosen | typed), "chosen_by_claude": len(chosen), "typed_by_you": len(typed), "never_used": len(never), "never_used_names": never,
                   "sessions_with_a_list": len(listed), "sessions_where_most_were_only_a_name": bare},
        "memory_notes": {"files": len(notes), "opened_in_another_session": opened},
        "memory_tools": servers,
    }


def one_skill(home, days, name, mine_only=False):
    """What Claude got about one skill, for each model, and in how many of those sessions it was used."""
    sessions = [s for s in read_logs(home, days) if s.got and s.model and not (mine_only and s.scripted)]
    used = lambda kind: {u.split(":")[-1].lower() for u in kind}
    wanted, models = name.split(":")[-1].lower(), collections.defaultdict(collections.Counter)

    def arrived(session):
        described = [d for n, (_, d) in session.got.items() if n.split(":")[-1].lower() == wanted]
        return "not_listed" if not described else "with_description" if any(described) else "only_the_name"

    for s in sessions:
        count = models[s.model]
        count["sessions"] += 1
        count[arrived(s)] += 1
        count["used_by_claude"] += wanted in used(s.chosen)
        count["typed_by_you"] += wanted in used(s.typed)
    last = max(sessions, key=lambda s: s.when, default=None)
    fields = ("sessions", "with_description", "only_the_name", "not_listed", "used_by_claude", "typed_by_you")
    return {
        "skill": name, "days": days, "until": datetime.date.today().isoformat(),
        "models": {m: {f: c[f] for f in fields} for m, c in sorted(models.items())},
        "last_list": last and {
            "model": last.model, "when": last.when, "this_skill": arrived(last), "skills": len(last.got), "characters": sum(size for size, _ in last.got.values()),
            "only_the_name": sum(not described for _, described in last.got.values()),
            "longest": dict(sorted(((n, size) for n, (size, _) in last.got.items()), key=lambda x: -x[1])[:5]),
        },
    }


def show_skill(k):
    if not k["models"]:
        print(f"No session of the last {k['days']} days has a list of skills. Run one with the model you use and try again: claude -p \"Say ok.\"")
        return
    print(f"{k['skill']}, the last {k['days']} days on this machine.\n")
    for model, c in k["models"].items():
        parts = [f"{c['with_description']} with its description", f"{c['only_the_name']} with only its name"] + ([f"{c['not_listed']} without it"] if c["not_listed"] else [])
        print(f"{model}: {c['sessions']} session{'s' * (c['sessions'] != 1)}, {', '.join(parts)}. Claude used it in {c['used_by_claude']}, you typed it in {c['typed_by_you']}.")
    last = k["last_list"]
    state = {"with_description": "had its description", "only_the_name": "was only a name", "not_listed": "was not there"}[last["this_skill"]]
    print(f"\nIn the last list, on {last['model']}, {k['skill']} {state}. The list had {last['skills']} skills in {last['characters']:,} characters, and {last['only_the_name']} were only a name.")
    print("The longest: " + ", ".join(f"{name} {size:,}" for name, size in last["longest"].items()) + ".")


def share(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "0%"


def show(m, names):
    scope = f"{m['scripted']} started by a script" if m["counted"] == m["sessions"] else f"counting the {m['counted']} you started"
    print(f"Claude Code on this machine, the last {m['days']} days. Sessions: {m['sessions']}, {scope}.\n")
    k = m["skills"]
    if k["installed_and_offered"]:
        print(f"Skills     {k['installed_and_offered']} installed, {k['used']} used: Claude chose {k['chosen_by_claude']}, you typed {k['typed_by_you']}.")
        print(f"           {k['never_used']} never ran ({share(k['never_used'], k['installed_and_offered'])}).")
        listed = k["never_used_names"] if names else k["never_used_names"][:8]
        if listed:
            more = k["never_used"] - len(listed)
            print("           " + ", ".join(listed) + (f" and {more} more (--names lists all)" if more else ""))
        if k["sessions_where_most_were_only_a_name"]:
            print(f"           In {k['sessions_where_most_were_only_a_name']} of {k['sessions_with_a_list']} sessions, most of them reached Claude as a bare name, with no description.")
    else:
        print("Skills     none installed was offered in these sessions.")
    n = m["memory_notes"]
    if n["files"]:
        print(f"Memory     {n['files']} notes written by Claude, {n['opened_in_another_session']} opened again in another session ({share(n['opened_in_another_session'], n['files'])}).")
    for name, x in m["memory_tools"].items():
        if x["sessions_with_it"] is None:
            print(f"Memory tool  {name}: called in {x['sessions_that_called_it']} sessions. It loads up front, so the logs do not say which sessions had it.")
        else:
            print(f"Memory tool  {name}: called in {x['sessions_that_called_it']} of the {x['sessions_with_it']} sessions that had it ({share(x['sessions_that_called_it'], x['sessions_with_it'])}).")
    if m["scripted"] and m["counted"] == m["sessions"]:
        print("\n--mine leaves out the sessions a script started.")
    print("\nCompare with the published measurements: https://github.com/ValorBrain/agent-reads")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--mine", action="store_true", help="leave out the sessions started by claude -p or the SDK")
    parser.add_argument("--skill", metavar="NAME", help="what Claude got about one skill, by model, and how often it was used")
    parser.add_argument("--json", action="store_true", help="print the numbers as JSON")
    parser.add_argument("--names", action="store_true", help="list every skill that never ran")
    parser.add_argument("--home", default=os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), help="Claude Code's folder")
    args = parser.parse_args()
    if not os.path.isdir(os.path.join(args.home, "projects")):
        sys.exit(f"No Claude Code sessions in {args.home}. Point --home at the folder that has projects/.")
    m = one_skill(args.home, args.days, args.skill, args.mine) if args.skill else measure(args.home, args.days, args.mine)
    if args.json:
        print(json.dumps(m, indent=2))
    elif args.skill:
        show_skill(m)
    else:
        show(m, args.names)


if __name__ == "__main__":
    main()
