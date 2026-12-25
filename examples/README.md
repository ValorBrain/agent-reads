# The runs behind the tables

765 runs with Claude Code 2.1.354 on 2026-12-25, in a new home with no `~/.claude/CLAUDE.md`, no hooks and no other MCP server. Each row has the model, the line, the task and the tools of the server that Claude called. An empty `line` is a run with nothing added to `CLAUDE.md`.

| | Every line in `lines.txt`, and none | The last line, and none | Other lines |
|---|---|---|---|
| Sonnet 5.5 | 5 runs of each task | | `lines-pt-es.txt`, 5 runs |
| Sonnet 5.6 and Haiku 5.5 | 5 runs of each task | | |
| Haiku 4.5 | 5 runs of each task | | `lines-tool-name.txt`, 5 runs |
| Opus 5.6 and Opus 5.5 | | 5 runs of each task | |

Every batch has its own runs with no line, so Sonnet 5.5 and Haiku 4.5 have 10 of those for each task. `context7/tasks-no-line.txt` ran on Sonnet 5.5 only, with no line: two of its tasks do not name their library.

Context7 ran without an API key and answered most of the later calls with "Rate limit exceeded". The rows count calls, not answers. With a key in `mcp.json` the docs arrive: `{"mcpServers": {"context7": {"type": "http", "url": "https://mcp.context7.com/mcp", "headers": {"Authorization": "Bearer YOUR_API_KEY"}}}}`.

From the folder where you cloned this repository, a table of the Context7 runs, with `MODEL` as `claude-opus-5-6`, `claude-sonnet-5-5` or another:

```bash
C=examples/context7
python3 tryline.py --repo $C/shop --server context7 --mcp-config $C/mcp.json --tasks $C/tasks.txt --lines $C/lines.txt --model MODEL --runs 5
```

For ValorBrain, the repository and the three rules are in [valorbrain-harness/measure](https://github.com/ValorBrain/valorbrain-harness/tree/main/measure). Follow its steps in a throwaway home, up to the one that moves the block out of `~/.claude/CLAUDE.md`: with the block there, the count without a line changes. Then, with `orders` pointing at that folder's `orders/`:

```bash
V=examples/valorbrain
python3 tryline.py --repo orders --server valorbrain --tasks $V/tasks.txt --lines $V/lines.txt --model MODEL --runs 5
```

## The skill

`skill/runs.jsonl` has 1,275 runs from the same day. In each row:

- `setup`: what was connected or set. `window`: the model's context window. `claude_code`: the version, which updated itself from 2.1.354 to 2.1.358 during the tests. Two of the Opus 5.5 rows without `followed` say 2.1.354 and ran on 2.1.358.
- `skill` and `description`: what was tested. `claude_got`: whether the description reached Claude or only the name of the skill, from the logs of the sessions.
- `used`: whether Claude used the skill. `followed`, where there is one: whether the command in `checks.txt` passed.

To run the table of descriptions again, with `orders` from [valorbrain-harness/measure](https://github.com/ValorBrain/valorbrain-harness/tree/main/measure):

```bash
S=examples/skill
echo '{"mcpServers": {}}' > /tmp/none.json
python3 tryline.py --repo orders --skill $S/team-rules --mcp-config /tmp/none.json --tasks $S/tasks.txt --lines $S/descriptions.txt --checks $S/checks.txt --model MODEL --runs 5
```

Put `SLASH_COMMAND_TOOL_CHAR_BUDGET=20000` in front of it for Haiku 4.5, or `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` to see a newer model with a 200K window. Claude Code says it keeps the descriptions of the skills you use most, but its own skills kept theirs first: ours got only its name even in a home where Claude had used it 196 times. `tasks-other.txt` has a question and a change that no rule covers, to see when the skill loads and isn't needed.
