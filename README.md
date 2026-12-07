# agent-skill-debug-method

A portable agent skill for debugging systematically instead of
guessing. Reproduce first, read the first error, isolate what
changed, test one hypothesis at a time, and verify the fix with the
original failing case. It works in Claude Code, Codex, and Gemini
CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook.

Most debugging time is not spent fixing. It is spent guessing.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-debug-method.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/debug-method` |
| Codex | `~/.codex/skills/debug-method` |
| Gemini CLI | `~/.gemini/skills/debug-method` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python app.py 2> debug.log
python scripts/trace_first.py debug.log
python scripts/trace_first.py debug.log --format json
```

It prints the first error with its file and line, then how often
each distinct error repeats. Exit codes: `0` no errors,
`2` errors found, `1` usage error.

## The method in five steps

1. **Reproduce** — one command, one input, one log file.
2. **First error** — the first error is usually the cause; the rest
   is fallout.
3. **Isolate** — what changed, smallest failing input, fails alone?
4. **One hypothesis** — one sentence, one test that would prove it
   wrong, one change at a time.
5. **Verify** — the original failing case, the suite, and a
   regression test.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 18 tests
```

## License

MIT
