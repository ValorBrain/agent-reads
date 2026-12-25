# agent-reads

Your team writes skills and memory notes for its coding agent. `reads.py` counts how many of them it opens, and how often it calls a memory tool. [`tryline.py`](#try-a-line-before-you-trust-it) tests which line in `CLAUDE.md` makes it look, and [which description](#or-the-description-of-a-skill) makes it use a skill.

```bash
curl -fsSLO https://raw.githubusercontent.com/ValorBrain/agent-reads/main/reads.py
python3 reads.py
```

```text
Claude Code on this machine, the last 30 days. Sessions: 157, 148 started by a script.

Skills     103 installed, 4 used: Claude chose 3, you typed 1.
           99 never ran (96%).
           …
           In 52 of 155 sessions, most of them reached Claude as a bare name, with no description.
Memory     169 notes written by Claude, 44 opened again in another session (26%).
Memory tool  valorbrain: called in 10 of the 50 sessions that had it (20%).
```

Each script is one file, Python 3.8 or later, no dependencies. `reads.py` reads the session logs Claude Code already keeps on your machine, makes no network call and never prints the text of a prompt.

That output is ours, and we did not know those numbers until we counted. A bare name means that [the list of skills was full](https://valorbrain.si/blog/claude-code-skill-not-triggering/): names stay, descriptions are dropped, and nothing on the screen says so. [Paste yours in an issue](https://github.com/ValorBrain/agent-reads/issues/new?template=your-numbers.yml) and it goes into the table.

## Claude ignores a skill of yours?

Let it find out why. This installs a skill that reads the same logs, says whether the description reached each model, looks at what else can stop it, and can test a new description on your own tasks:

```bash
npx skills add ValorBrain/agent-reads
```

Then ask: "Why doesn't Claude use my skill?" The first step works without installing anything, with `python3 reads.py --skill NAME`. This is one of our skills, in part of that output:

```text
context-budget-guard, the last 30 days on this machine.

claude-opus-4-7: 24 sessions, 24 with its description, 0 with only its name. Claude used it in 0, you typed it in 0.
claude-sonnet-4-6: 39 sessions, 0 with its description, 39 with only its name. Claude used it in 0, you typed it in 0.
```

## How it compares

![One dot per source, in three columns. Left alone: median 28%. Told by one line: median 90%. A hook delivers the text: 90% to 100%.](chart.png)

On December 24, 2026 we collected 49 public sources that measured this. Left alone, the median source saw the agent open what was written in 28% of its runs (31 sources). With one line telling it to look, the median was 90% (17 sources). 9 people and teams counted their installed skills, and between 46% and 97% had never been used in the period.

The sources count different things and most tests are small, so read the medians as a summary. [The article](https://valorbrain.si/research/do-ai-agents-read-what-you-wrote/) says what goes wrong when the agent does not look, what to do about it, and how much the medians move with other readings.

**Alone**: it was available and nothing said to look. **Told**: a line in `CLAUDE.md`, in the prompt or in the server's instructions said so. **With a hook**: a script put the text in the context, or only reminded the agent to look (\*). † The author makes the memory or search tool that was measured, us included. Our rows stay out of the medians.

### Tests

| Who measured | What was written | Alone | Told | With a hook |
|---|---|---|---|---|
| [Microsoft 365](https://devblogs.microsoft.com/microsoft365dev/behind-spfx-dev-skills-testing-what-agents-know-and-fixing-what-they-miss/), Sep 2026 | documentation server (context7) in GitHub Copilot; it loaded in 2 of 5 runs | 0 of 2 |  |  |
| [JetBrains](https://blog.jetbrains.com/ai/2026/07/ponytail-skill-claude-tested/), Jul 2026 | a skill meant for any coding task | 0 of 10 |  |  |
| [LangChain](https://www.langchain.com/blog/evaluating-skills), Mar 2026 | a LangChain skill, on one task | never | up to 70% |  |
| [Hypermnesia †](https://github.com/tweibley/hypermnesia/blob/main/evals/RESULTS.md), Jul 2026 | memory tool, on tasks whose note states the rule | 0 of 12 | 12 of 12 | 12 of 12 |
| [ValorBrain †](https://valor.digital/guias/o-agente-tinha-a-regra-na-memoria-e-nao-consultou/), Dec 2026 | three rules in a memory tool, on Sonnet 5.5 | 0 of 15 | 15 of 15 | 15 of 15 |
| [ValorBrain †](https://github.com/ValorBrain/valorbrain-harness/tree/main/measure), Dec 2026 | three rules in a memory tool, in OpenRig, on Sonnet 5.5 | 0 of 15 | 15 of 15 | 15 of 15 |
| [Codeminer42](https://blog.codeminer42.com/stop-putting-best-practices-in-skills), Apr 2026 | skills, counted per turn in conversations of 3 or 4 turns | 1 of 15 | 5 of 15 | 10 of 15 \* |
| [XO Labs](https://docs.xo.builders/research/experiments/the-incurious-agent), Jun 2026 | a `memory/` folder in the repository | 1 of 12 |  |  |
| [Expo](https://expo.dev/blog/your-skills-need-an-evaluation-mechanism), Oct 2026 | Expo's skills, on 10 app-building tasks; 55% with an entry skill | 9% |  |  |
| [Alexein †](https://alexein.ai/blog/coding-agent-team-knowledge), Nov 2026 | search over the team's messages | 3 of 30 |  | 24 of 30 \* |
| [Kadence †](https://kadence.guru/blog/agents-ignore-the-instruction), Sep 2026 | journal of decisions in the repository | 1 of 10 | 0 of 10 | 9 of 10 |
| [Augment Code](https://augmentcode.com/blog/how-to-write-good-agents-dot-md-files), Apr 2026 | documents in `_docs/`, across hundreds of sessions | under 10% | over 90% |  |
| [ntucker](https://github.com/ntucker/user-kit/pull/39), Dec 2026 | a skill about writing skills | 1 of 9 | 9 of 9 | 5 of 6 \* |
| [Serhii Romanov](https://towardsdatascience.com/a-session-start-hook-raised-claude-code-skill-firing-from-15-to-62), Nov 2026 | six skills for testing code, asked for indirectly | 15% |  | 62% \* |
| [Claude Code研究所](https://www.claude-code-lab.com/blog/claude-code-agents-md), Nov 2026 | `AGENTS.md`, when `CLAUDE.md` does not point to it | 5 of 18 | 6 of 6 |  |
| [AI Tool Labs](https://aitoollabs.dev/posts/claude-code-mcp-alwaysload), Oct 2026 | search over notes, vague name; 20 of 24 with a clear one | 7 of 24 |  |  |
| [yishait-tailor](https://github.com/anthropics/claude-code/issues/96361), Oct 2026 | rules tied to a folder, Opus in auto mode | 5 of 15 | 15 of 15 |  |
| [relate-coding-memory †](https://github.com/tomasonjo/relate-coding-memory/blob/HEAD/eval/memory-qa/README.md), Dec 2026 | memory tool, on questions that the code does not answer | 7 of 18 |  |  |
| [repowise †](https://repowise.dev/blog/mcp/your-mcp-server-is-probably-not-being-called), Aug 2026 | code search tools; told, in a second test | 13 of 30 | 2 of 9 |  |
| [Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals), Jan 2026 | a skill with the Next.js 16 docs | 44% | over 95% |  |
| [UiPath](https://coder-eval.com/blog/does-your-claude-skill-trigger), Jul 2026 | about 20 of the company's skills | 418 of 902 |  |  |
| [HeyBrain †](https://heybrain.io/blog/ai-coding-agents-break-earlier-decisions), Nov 2026 | search over decisions from earlier sessions | 17 calls in 36 |  | 33 of 36 |
| [SlashML †](https://slashml.ai/research/ambient-memory), Nov 2026 | memory tool, when an earlier rule applied | 52% |  |  |
| [Scott Spence](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals), Feb 2026 | Svelte skills | 12 of 22 |  | 22 of 22 \* |
| [Dexter Huang](https://coffeeshooters.com/content/skill-fired-is-not-skill-worked-en), Sep 2026 | one skill among 89; 100% when it was the only one | 5 of 9 |  |  |
| [uteke †](https://github.com/codecoradev/uteke/blob/develop/benchmarks/mcp-recall/README.md), Dec 2026 | memory tool, when the request does not mention the past | 13 of 18 | 18 of 18 |  |
| [Umar](https://umar.codes/skill-creator-trigger-eval), Nov 2026 | four skills, with no other tool allowed | 61 of 72 |  |  |
| [HITL Systems](https://github.com/hitl-systems/agent-memory-experiment), Dec 2026 | search over decisions; the wrong word all 18 times | 18 of 20 | 20 of 20 |  |
| [greyngs](https://greyngs.github.io/skill-dose-bench/posts/skill-listing-truncation), Dec 2026 | a skill whose description is visible; 19% when it is cut | 108 of 108 |  |  |
| [Eugene Olshenbaum †](https://dev.to/olshen/testing-a-shared-memory-store-against-claude-codes-built-in-memory-4cdi), Dec 2026 | project memory; told, GLM in 33 of 87 and Haiku in all |  | 120 of 174 | 95% and 90% |
| [Ilja Nevolin †](https://nevolin.be/assets/blog/coding-agents-shared-team-memory/report.pdf), Oct 2026 | memory shared by a team's agents |  | 88% | 24 of 24 |
| [e-dash](https://zenn.dev/edash_tech_blog/articles/c3081d65f597ba), Dec 2026 | docs; 89.5% with decision records |  | 94.5% |  |

### Real work

| Who measured | What was written | Alone | Told | With a hook |
|---|---|---|---|---|
| [Root, on Fork](https://dev.to/rootoffork/do-your-ai-agents-memory-files-ever-get-read-count-the-opens-5-of-386-sessions-and-where-the-4pei), Nov 2026 | a lessons file, in sessions since July | 5 of 386 |  | 0 of 49 \* |
| [Smarter](https://blog.smarter.sh/2026/10/17/claude-code-data-sources), Oct 2026 | the project's skill, in sessions that changed code | 5 of 33 | 47 of 61 |  |
| [Roberto Campos](https://github.com/mvschwarz/openrig/discussions/2919), Nov 2026 | written decisions, in a fleet of agents | 16% |  |  |
| [Davis Cole](https://daviscole.com/posts/garbage-collecting-ai-memory), Sep 2026 | memory notes; sessions that opened at least one | 245 of 607 |  |  |
| [CryptoFlex](https://www.cryptoflexllc.com/blog/claude-harness-modernization-2-memory), Oct 2026 | memory, in sessions with a person |  |  | 44 of 48 \* |
| [slowbench](https://slowbench.com/blog/agents/search-mode-ran-zero-searches), Oct 2026 | 170 notes, in one real run with 47 tool calls |  | 0 searches |  |
| [openrig-honcho †](https://github.com/GravLabs/openrig-honcho/blob/main/docs/research/MEMORY-LANDSCAPE.md), Nov 2026 | memory, in a team of agents | 1 search in 2.5 days |  |  |

### Written and never opened

| Who counted | Never used | Out of | Period |
|---|---|---|---|
| [Zero Draft Lab](https://zerodraftlab.com/claude-skill-usage-count), Dec 2026 | 97% | 155 skills | 4 days |
| [ValorBrain](https://github.com/ValorBrain/agent-reads), Dec 2026 | 96% | 103 skills | 30 days, one server |
| [AIディア](https://aidia.pengi-n.co.jp/articles/claude-code-skills/), Sep 2026 | 95% | 64 skills | 35 days |
| [picklog](https://picklog.cc/blog/claude-code-skills-vs-agents), Aug 2026 | 95% | 78 skills | 2,905 sessions |
| [kenimo49](https://qiita.com/kenimo49/items/8a8cc8d3b8f5739ffebc), Nov 2026 | 91% | 101 skills | 28 days, sessions from one folder |
| [Malik Chohra](https://codemeetai.substack.com/p/how-to-see-where-your-claude-code), Nov 2026 | 72% | 253 skills | 39 days |
| [Sergei Frangulov](https://dev.to/sfrangulov/i-installed-116-claude-code-skills-after-30-days-id-used-35-1f50), May 2026 | 70% | 116 skills | 30 days |
| [halil](https://halilneed.medium.com/i-have-38-agent-skills-ten-of-them-have-never-fired-6e908ee56a35), Aug 2026 | 63% | 16 skills | 90 days |
| [The Tinker Zone](https://thetinkerzone.com/claude-code-skills), Nov 2026 | 49% | 127 skills | 30 days |
| [Link and Motivation](https://link-and-motivation.hatenablog.com/entry/claude-code-skills-usage-analysis), Aug 2026 | 46% | 123 skills | 883 sessions of one team |
| [ValorBrain](https://github.com/ValorBrain/agent-reads), Dec 2026 | 74% | 169 memory notes | 30 days, one server |
| [Adrian Verdan](https://dargel-solutions.de/en/essays/agent-memory-is-write-only), Dec 2026 | 61% | 1,542 memory notes | August to December |
| [RAID](https://www.raid-japan.net/blog/ai/ai-memory-dormancy-rate.html), Sep 2026 | 56% | 213 memory notes | 23 sessions |
| [Davis Cole](https://daviscole.com/posts/garbage-collecting-ai-memory), Sep 2026 | 51% | 237 memory notes | up to September 8 |
| [Picsou](https://github.com/Cloeille/picsou-finance/issues/1099), Dec 2026 | 95% | 252 documentation files | 54 runs on 3 tasks |

[`data/`](data) has the same rows in CSV and JSON, with the exact sentence behind each number.

## Try a line before you trust it

`tryline.py` copies your repository, adds a line to the `CLAUDE.md` of the copy, gives Claude a task and looks at whether it called your MCP server. It does that for each task, with each line and with none. Run it from another folder, or Claude finds your list of lines in the copies:

```bash
REPO=$PWD && cd "$(mktemp -d)"
curl -fsSLO https://raw.githubusercontent.com/ValorBrain/agent-reads/main/tryline.py
printf 'Add pagination to the orders page\nWrite a script that exports the orders to a spreadsheet\n' > tasks.txt
printf 'Always use Context7 for library documentation.\n' > lines.txt
python3 tryline.py --repo "$REPO" --server context7 --tasks tasks.txt --lines lines.txt
```

It writes only to the copies, but Claude runs as you: your `~/.claude/CLAUDE.md` and hooks apply, Bash is allowed, and so is every tool of the server. Test a server that can write against a test account. The server has to load in a new folder, so add it with `claude mcp add --scope user` or pass its JSON with `--mcp-config`. A session in which it did not load is reported and not counted. The sessions run on the model in your settings, and the output says which it was. Try another with `--model`.

### Or the description of a skill

With `--skill`, each line of the file is a candidate for the `description` in `SKILL.md`, and the first count is with the one it has now:

```bash
printf 'This team has rules that the files here do not show, such as how to name things. Use this skill before you write or change anything, even when the task looks simple.\n' > descriptions.txt
python3 tryline.py --repo "$REPO" --skill "$REPO/.claude/skills/our-rules" --tasks tasks.txt --lines descriptions.txt
```

It also reads the log of each session and tells you when the description didn't reach Claude. [The list of skills has a limit](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short), and what doesn't fit is dropped with no warning on the screen. `--checks` takes a file with one shell command for each task. It runs in the copy after the session, and the table gets a column with the runs in which it exited with 0.

On December 25, 2026 we tested one skill with three rules that no task mentioned. These are the runs that used it, out of 15:

| Description | Opus 5.6 | Sonnet 5.6 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 | Haiku 4.5 \* |
|---|---|---|---|---|---|---|
| The team's conventions for migrations, API changes and dependencies. | 15 | 15 | 15 | 14 | 12 | 0 |
| Conventions for this repository: … Use when adding a migration, changing an endpoint or adding a dependency. | 15 | 15 | 15 | 15 | 14 | 1 |
| Read the team's rules before every task. | 15 | 15 | 15 | 15 | 0 | 0 |
| This team has rules that the files here do not show, such as … Use this skill before you write or change anything, even when the task looks simple. | 15 | 15 | 15 | 15 | 15 | 0 |
| REQUIRED before every task. Do not write or change anything until you have used this skill. | 15 | 15 | 15 | 15 | 15 | 9 |
| Only the name got through: `team-rules`, in a 200K window | 15 | 15 | 8 † | 5 | 0 | 0 |

\* Haiku 4.5 has a 200K window, and there no description of ours got through, although it was the only skill in the repository. In the first five rows we raised the limit for it.
† In 2 more runs it opened the skill's file on its own and followed the rule.

[The guide](https://valorbrain.si/blog/claude-code-skill-not-triggering/) says how to check yours and what else stopped our skill, and [`examples/skill`](examples/skill) has the 1,275 runs.

## What six models did

We ran it on December 25, 2026 with Claude Code 2.1.354 and two servers: [ValorBrain](https://valorbrain.si), where a team keeps its rules, and [Context7](https://github.com/upstash/context7), which has library docs. Three tasks for each, five runs or more of each task. These are the runs that called the server:

| Model | Team's rules, nothing in `CLAUDE.md` | Team's rules, with a line | Library docs, nothing | Library docs, with a line |
|---|---|---|---|---|
| Opus 5.6 | 14 of 15 | 15 of 15 | 15 of 15 | 15 of 15 |
| Sonnet 5.6 | 15 of 15 | 15 of 15 | 15 of 15 | 15 of 15 |
| Haiku 5.5 | 6 of 15 | 15 of 15 | 12 of 15 | 15 of 15 |
| Opus 5.5 | 1 of 15 | 15 of 15 | 15 of 15 | 15 of 15 |
| Sonnet 5.5 | 0 of 30 | 15 of 15 | 20 of 30 | 15 of 15 |
| Haiku 4.5 | 0 of 30 | 5 of 15 | 17 of 30 | 11 of 15 |

None of the tasks about the team's rules said that there was a rule. Two of the three about library docs named the library. Context7 ran without an API key. On every model but Sonnet 5.5 it answered most calls with "Rate limit exceeded", so the two library columns count the decision to call, not docs that arrived. The lines were:

> The team's rules are in ValorBrain, and this repository does not show them. Before you change code, look them up in ValorBrain.

> The libraries pinned in requirements.txt are newer than your training data, and this repository does not show what changed. Before you write code that uses one of them, look it up in Context7.

"Always use…" did about as well. "If you need…, use…" was the weakest: 4 of 15 on Haiku 5.5, 10 of 15 on Sonnet 5.5 and none on Haiku 4.5, for the team's rules. [The guide](https://valorbrain.si/blog/claude-code-does-not-use-mcp-server) has the numbers for each line on the team's rules, for the three models that needed one. [`examples/`](examples) has the tasks, the lines and all 765 runs. They count calls. They do not say whether the answer got better.

## What `reads.py` counts

- **Skills.** The skills and commands that you installed (yours, your projects' and your plugins') and that Claude Code offered in the period. The ones that ship with Claude Code are left out. *Used* means that Claude called the skill or read its `SKILL.md`, or that you typed its name. Claude Code's own `/skill-doctor` lists the skills loaded in the session, with the cost and the uses of each one. This script looks at all your projects, counts the sessions in which only the names got through, and covers notes and memory tools.
- **Memory.** The notes in `~/.claude/projects/*/memory`, except `MEMORY.md`, which is always loaded. *Opened again* means that a session other than the one that wrote the note opened it in the period. A search over all the notes (`grep … memory/*.md`) does not count.
- **Memory tools.** MCP servers whose tools have names such as `memory`, `recall` or `knowledge`. *Called* means at least one call in the session.

A subagent counts with the session that started it. Claude Code deletes logs after 30 days unless you raise [`cleanupPeriodDays`](https://code.claude.com/docs/en/settings), so `--days 90` may not have 90 days to read.

| Option | |
|---|---|
| `--skill NAME` | what Claude got about one skill, by model, and how often it was used |
| `--mine` | leave out the sessions started by `claude -p` or the SDK |
| `--days 90` | another period |
| `--names` | list every skill that never ran |
| `--json` | the same numbers, for a script |
| `--home DIR` | another Claude Code folder |

## Add your numbers

Two ways, both through [an issue](https://github.com/ValorBrain/agent-reads/issues/new/choose): paste the output of the script, or send the link to something you published. For a link we need the number, out of how many, and what was counted. If we misread your page, say so and we fix it.

[ValorBrain](https://valorbrain.si) maintains this list. We make a shared memory for teams and their agents, so we have a stake in the answer. Some replies in the issues are written by an AI agent, which says so.

## License

The script is [MIT](LICENSE). The data is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use it with a link to this repository. Each quote belongs to its author.
