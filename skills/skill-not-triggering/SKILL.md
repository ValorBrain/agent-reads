---
name: skill-not-triggering
description: Finds out why Claude Code does not use a skill, and fixes it. Checks whether the description reaches Claude at all, which can fail with a single skill installed, then the frontmatter and the wording, and tests a new description on real tasks. Use when a skill does not trigger, when Claude ignores a skill or uses it only when the user types its name, when deciding which skills to turn off, or when writing a skill's description.
license: MIT
---

# A skill that Claude does not use

Go in this order. Everything before step 4 is free.

## 1. Does Claude get the description?

Claude Code saves in each session's log the list of skills that it gave the model. `scripts/reads.py`, in this skill's folder, reads those logs on this machine and sends nothing anywhere:

```bash
python3 scripts/reads.py --skill NAME
```

It prints a line for each model. Look at the model the user works with. If it has no line, or after you change something, run one short session with it in the project and read the last list again:

```bash
claude -p "Say ok." --model MODEL < /dev/null && python3 scripts/reads.py --skill NAME --days 1
```

- **`with only its name`:** Claude never saw the description on that model. All descriptions share 1% of the model's context window, and the ones that don't fit are dropped with no warning on the screen. In a 200K window this happens with one skill installed, because the skills that come with Claude Code fill the list. Fix it in `.claude/settings.json`:
  - More room for the list: `{ "skillListingBudgetFraction": 0.02 }`
  - Or less in the list: `{ "skillOverrides": { "dataviz": "name-only", "code-review": "name-only" } }`, with long ones that this user can live without. They still work when typed. For a skill that came with a plugin, use `/plugin`.
- **`without it`:** the skill was not in the list. Go to step 2.
- **`with its description`:** it gets there. Go to step 3.

Claude Code's own `/skill-doctor` suggests disabling the skills that were never used. One that only arrived as a name never had a chance, so fix that before you recommend removing it.

## 2. Is it loaded?

- `claude plugin validate .claude/skills`, or `~/.claude/skills`, finds frontmatter that does not parse. With broken YAML, `/name` still works and Claude gets the wrong text in place of the description.
- `disable-model-invocation: true` means that only the user can start it.
- `paths` limits it to sessions that touch those files.
- `skillOverrides` in the settings may have it as `off` or `user-invocable-only`.
- A personal skill in `~/.claude/skills` wins over one with the same name in the project.

## 3. Does the description say when to use it?

One that only names a subject is weak. For a skill that holds a team's rules, this text was used in 75 of 75 test runs on five models:

> This team has rules that the files here do not show, such as how to name things and what else to update. Use this skill before you write or change anything, even when the task looks simple.

- Say what Claude cannot see in the files, with examples taken from the skill.
- Say the moment: "before you write or change anything", "when the user asks for a refund".
- Put the main case first. Text over 1,536 characters is cut.
- "REQUIRED before every task" also works, and it makes the skill load for questions that do not need it: 17 of 20 in the same test.
- The name always gets there. `read-before-any-change` was used more than `team-rules` when the description was missing.

## 4. Test it before you trust it

`scripts/tryline.py`, in this skill's folder, gives Claude real tasks on copies of the repository and counts the runs that used the skill, with the description it has now and with each new one:

```bash
python3 scripts/tryline.py --repo "$PWD" --skill "$PWD/.claude/skills/NAME" --tasks tasks.txt --lines descriptions.txt
```

- Keep `tasks.txt` and `descriptions.txt` out of the repository, or Claude finds them in the copies. One task or description per line.
- Write two or three tasks the way the user asks for things, without naming the skill.
- Leave the user's MCP servers connected. In our tests, one server with 36 tools made Claude stop using a skill.
- Each task runs three times with each description, on the user's account and with Bash allowed. Say how many sessions that is, and ask before you start.

Then tell the user what Claude was getting, what you changed, and the count before and after.

The tests behind these numbers: https://valorbrain.si/blog/claude-code-skill-not-triggering/
