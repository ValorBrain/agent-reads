# The runs behind the table

225 runs with Claude Code 2.1.354 and Sonnet 5.5 on 2026-12-25, in a new home with no `~/.claude/CLAUDE.md`, no hooks and no other MCP server. Each row has the line, the task and the tools of the server that Claude called.

From the folder where you cloned this repository, Context7 with the three lines, with none, and with the last line in Portuguese and Spanish:

```bash
C=examples/context7
python3 tryline.py --repo $C/shop --server context7 --mcp-config $C/mcp.json --tasks $C/tasks.txt --lines $C/lines.txt --model claude-sonnet-5-5 --runs 5
python3 tryline.py --repo $C/shop --server context7 --mcp-config $C/mcp.json --tasks $C/tasks-no-line.txt --lines /dev/null --model claude-sonnet-5-5 --runs 5
python3 tryline.py --repo $C/shop --server context7 --mcp-config $C/mcp.json --tasks $C/tasks.txt --lines $C/lines-pt-es.txt --model claude-sonnet-5-5 --runs 5
```

For ValorBrain, the repository and the three rules are in [valorbrain-harness/measure](https://github.com/ValorBrain/valorbrain-harness/tree/main/measure). Follow its steps in a throwaway home, up to the one that moves the block out of `~/.claude/CLAUDE.md`: with the block there, the count without a line changes. Then, with `orders` pointing at that folder's `orders/`:

```bash
V=examples/valorbrain
python3 tryline.py --repo orders --server valorbrain --tasks $V/tasks.txt --lines $V/lines.txt --model claude-sonnet-5-5 --runs 5
python3 tryline.py --repo orders --server valorbrain --tasks $V/tasks.txt --lines $V/lines-pt-es.txt --model claude-sonnet-5-5 --runs 5
```
