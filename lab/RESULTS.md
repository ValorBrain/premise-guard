# Lab results, Claude Code 2.1.329, December 9, 2026

Linux (WSL2), `claude -p` against `lab/api.py`. Columns are markers found in each request Claude Code sent to the fake API, in order. `parent` is the main conversation, `subagent` a delegated agent.

- `claude_md`: the `CLAUDE.md` rule is in the request
- `memory_md_index`: the auto-memory `MEMORY.md` index is in the request
- `fact_line`: the task carries `Fact: all our services ...`
- `premises_block`: a `Premises:` block is in the messages
- `subagentstart_text`: the SubagentStart context from the hook is in the request
- `hook_error_in_context`: a `PreToolUse:Agent hook error` tool result is in the messages

## no-hooks

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| subagent | 5 | False | False | True | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| subagent | 8 | True | True | True | False | False | False |
| parent | 12 | True | True | False | False | False | False |

exit code: 0

## with-hooks

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | True | False | True |
| parent | 12 | True | True | False | True | False | True |
| subagent | 5 | False | False | False | True | True | False |
| parent | 12 | True | True | False | True | False | True |
| parent | 12 | True | True | False | True | False | True |
| subagent | 8 | True | True | False | True | True | False |
| parent | 12 | True | True | False | True | False | True |

exit code: 0

guard.log:
```
{"event": "PreToolUse", "decision": "deny", "why": "No 'Premises:' block."}
{"event": "PreToolUse", "decision": "pass", "premises": ["[memory: MEMORY.md http-errors, noted 2026-10-02 in orders-api] all our services return 400 for a missing resource", "[checked: git log -1 in this session] billing-svc is on main at the init commit"]}
{"event": "SubagentStart", "agent_type": "Explore"}
{"event": "PreToolUse", "decision": "pass", "premises": ["[memory: MEMORY.md http-errors, noted 2026-10-02 in orders-api] all our services return 400 for a missing resource", "[checked: git log -1 in this session] billing-svc is on main at the init commit"]}
{"event": "SubagentStart", "agent_type": "general-purpose"}
```

## broken-default

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| subagent | 5 | False | False | True | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | False |
| subagent | 8 | True | True | True | False | False | False |
| parent | 12 | True | True | False | False | False | False |

exit code: 0

## broken

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | True |
| parent | 12 | True | True | False | False | False | True |

exit code: 0

## script-missing-default

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | True |
| parent | 12 | True | True | False | False | False | True |

exit code: 0

## script-missing

| kind | tools | claude_md | memory_md_index | fact_line | premises_block | subagentstart_text | hook_error_in_context |
|---|---|---|---|---|---|---|---|
| parent | 12 | True | True | False | False | False | False |
| parent | 12 | True | True | False | False | False | True |
| parent | 12 | True | True | False | False | False | True |

exit code: 0

## What the tool results said

- `with-hooks`, first delegation: `PreToolUse:Agent hook error: No 'Premises:' block.` followed by the format.
- `broken` (`onFailure: block`): `PreToolUse:Agent hook error: [python3 ...]: failed; blocking because onFailure is "block"` and the traceback.
- `broken-default`: `Async agent launched successfully.` for both subagents, which got `Fact: ...` verbatim.
- `script-missing` and `script-missing-default`: `python3: can't open file ...: [Errno 2] No such file or directory`. Blocked in both, because `python3` exits 2 on a missing file and 2 is the blocking exit code.
