# premise-guard

A Claude Code hook that stops a subagent from receiving a memory note as a fact.

When Claude Code delegates to a subagent, the parent model writes the brief. Nothing in that brief separates what the parent checked a minute ago from what it read in a two-month-old note, so a note like "all our services return 400 for a missing resource" can arrive as `Fact: ...`. The subagent has no way to tell. That is [anthropics/claude-code#114523](https://github.com/anthropics/claude-code/issues/114523), a re-raise of [#97139](https://github.com/anthropics/claude-code/issues/97139), which the stale bot closed as not planned.

`premise_guard.py` makes the parent label every premise it hands down:

```text
Premises:
- [memory: MEMORY.md http-errors, noted 2026-10-02 in orders-api] all our services return 400 for a missing resource
- [checked: git log -1 in this session] billing-svc is on main at the init commit
```

One file, two hook events, Python 3 standard library only.

- **PreToolUse** on `Agent|Task`: the delegation prompt needs a `Premises:` block where every line starts with `[checked: how]` or `[memory: where, date]`, with a source inside the brackets and a claim after them. `Premises: none` passes. Anything else is denied, and the parent gets the reason and the format as a tool error, so it can delegate again.
- **SubagentStart**: adds context to every subagent saying what the two labels mean, to check a `[memory]` premise before relying on it, and to end its summary with one line per `[memory]` premise: confirmed, contradicted (with evidence), or not checked. This reaches Explore and Plan too, which start without your `CLAUDE.md`.

## Install

```bash
mkdir -p .claude/hooks
curl -so .claude/hooks/premise_guard.py https://raw.githubusercontent.com/ValorBrain/premise-guard/main/premise_guard.py
```

Merge [`examples/settings.json`](examples/settings.json) into `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Agent|Task",
        "hooks": [{ "type": "command", "onFailure": "block",
          "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/premise_guard.py\"" }] }
    ],
    "SubagentStart": [
      { "hooks": [{ "type": "command",
          "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/hooks/premise_guard.py\"" }] }
    ]
  }
}
```

Then tell the model the format in `CLAUDE.md`, so the first delegation isn't a wasted round trip:

```markdown
When you delegate to a subagent, end the prompt with a `Premises:` block.
One line per thing the subagent should take as given:
[checked: <how, in this session>] <claim>  or  [memory: <where it came from, date>] <claim>.
Write `Premises: none` when there are none.
```

`PREMISE_GUARD_LOG=/path/to/file` appends one JSON line per decision. A log path the script can't write is reported on stderr and doesn't change the decision.

### Keep `onFailure: block`

We tested it on Claude Code 2.1.329 ([lab results](lab/RESULTS.md)). A hook that raises an exception (exit code 1) without `onFailure` is a non-blocking error: both delegations went ahead, and the subagents got `Fact: ...` verbatim. With `"onFailure": "block"`, the same broken hook blocked both. A *missing* script blocked either way, but only because `python3` exits with code 2 when it can't open the file, and exit code 2 is Claude Code's blocking code. Don't rely on that.

## What the lab measured

Claude Code 2.1.329 on Linux, `claude -p` against a local fake Messages API ([`lab/api.py`](lab/api.py)) that plays a fixed list of parent turns and logs every request. No model is called, so this measures what Claude Code sends, not what a model would decide. Each run gets a fresh git repo with a one-line `CLAUDE.md` ("Memory notes are claims, not facts") and an auto-memory `MEMORY.md` holding the 400 note. The parent delegates the same task to Explore and to general-purpose.

| Run | Explore received | general-purpose received |
| --- | --- | --- |
| No hooks | 5 tools, `Fact: ...` verbatim. No `CLAUDE.md`, no `MEMORY.md` | 8 tools, `CLAUDE.md` and the `MEMORY.md` index (as "user's auto-memory"), and `Fact: ...` verbatim |
| premise-guard | First delegation denied (`No 'Premises:' block.`). Then the labelled `Premises:` block and the SubagentStart text | Labelled block, SubagentStart text, plus `CLAUDE.md` and `MEMORY.md` |
| Hook raises, no `onFailure` | `Fact: ...` verbatim: the check silently didn't run | Same |
| Hook raises, `onFailure: block` | Blocked | Blocked |

The docs say the main conversation's auto memory isn't loaded into a subagent. On 2.1.329 general-purpose got the `MEMORY.md` index anyway, so it had the note and the "fact" in context with nothing tying them together. Check what your version sends.

Reproduce: `lab/run.sh <label> none|hooks|broken|broken-default|missing|missing-default lab/seq-base.json` (use `lab/seq-hooks.json` for `hooks`). Needs `claude` on PATH; no API key. Raw request logs stay local because they contain Claude Code's own system prompt; [`lab/summarize.py`](lab/summarize.py) writes the marker table in `lab/res/<label>/summary.md`.

Unit tests: `python3 -m unittest -v tests/test_premise_guard.py` (19 cases: no block, `none`, labelled, unlabelled, empty label, label with no claim, wrapped item, numbered list, markdown heading, the `Task` tool name, an unwritable log path, and others).

## What it doesn't do

- It checks the shape of the block, not the rest of the prompt. A model can still write "Fact:" in the task text and a labelled block below it.
- A label makes the source visible. It doesn't make the subagent verify anything: the lab used a fixed script instead of a model, so how often a real model writes good labels, or a subagent checks a `[memory]` premise, is not measured.
- Not tested: Plan, the built-in `web-fetch` agent (runs SubagentStart hooks only from managed settings), custom subagents, forks, the `Task` matcher inside Claude Code, Codex.
- It doesn't fix the note. If a subagent contradicts a premise, correct the note where the next session will read it, with the date and the evidence.

## Background

Longer write-up with the docs we read and a comparison with Codex subagents: [A memory note reached the subagent as fact](https://docs.valorbrain.com.br/en/docs/guides/memory-notes-subagent-premises). It's on the ValorBrain docs site; we build ValorBrain, a shared-memory service for agent teams. This hook doesn't need it or call it.

MIT licensed.
