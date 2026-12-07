---
name: debug-method
description: "Debug systematically instead of guessing: reproduce first, read the first error, isolate what changed, test one hypothesis at a time, and verify the fix with the original failing case. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when something breaks and you do not know why, when a fix did not work, or when the same bug keeps coming back."
---

# Debug method

Most debugging time is not spent fixing. It is spent guessing. This
skill replaces guessing with a short, repeatable method: reproduce,
read the first error, isolate what changed, test one hypothesis at
a time, verify with the failing case.

## When to use it

- Something breaks and you do not know why.
- A fix did not work.
- The same bug keeps coming back.
- The error message is long and you are reading the last line.

## How it works

### 1. Reproduce it, and save the log

Get the failing case before touching anything. One command, one
input, one log file. If you cannot reproduce it, you cannot verify
a fix -- write down exactly what you tried and what happened
instead of fixing blind.

```bash
python app.py 2> debug.log
```

### 2. Read the first error, not the last

The first error is usually the cause. Everything after it is
usually fallout. Use the tool to find it:

```bash
python scripts/trace_first.py debug.log
```

Output:

```
First error: ValueError: bad value
Location: app.py:4 in run
  2x  ValueError: bad value
2 error(s) in total
```

Exit codes: `0` no errors, `2` errors found, `1` usage error.
`--format json` prints the full report. The tool parses Python
tracebacks and generic `ERROR` / `FATAL` / `CRITICAL` log lines,
and counts how often each distinct error repeats -- a bug that
fires a hundred times is a different bug from one that fires once.

### 3. Isolate what changed

Ask, in this order:

1. What changed since it last worked? Code, config, data, versions.
2. What is the smallest input that still fails? Halve the input
   until removing one more thing makes the bug disappear.
3. Does it fail in isolation? One test, one function, one file.

If nothing changed, the bug was always there and something else
started exercising it. Say which one it is.

### 4. One hypothesis at a time

Write the hypothesis in one sentence, then the test that would
prove it wrong:

- Hypothesis: "The file is empty because the download failed."
- Test: check the file size and the download's exit code.

Change one thing, run the failing case, read the result. If the
hypothesis survives, it was wrong -- write the next one. Never
change two things at once: then you cannot tell which one fixed
it, and you cannot tell which one broke the next thing.

### 5. Fix, then verify with the failing case

Run the exact command from step 1 again. Then run the test suite.
Then add a regression test that fails without the fix and passes
with it -- a bug without a regression test is a bug that comes
back.

## Rules

- Never fix by guessing. A fix without a hypothesis is a change
  you cannot explain.
- Never change two things at once.
- Never read only the last line of a traceback. Read the first
  error.
- Never close a bug without reproducing the fix. "It should work
  now" is not verification.
- Never delete the log. Keep `debug.log` until the bug is closed;
  the next person debugging the same area needs it.
- If the same error repeats a hundred times, fix the loop that
  repeats it, not the error.

## Scripts

- `scripts/trace_first.py` -- stdlib-only first-error finder:
  Python tracebacks + generic error lines, repeat counts,
  `--format json`, exit `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/debug-method/`
- **Codex:** copy it to `~/.codex/skills/debug-method/`
- **Gemini CLI:** copy it to `~/.gemini/skills/debug-method/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
