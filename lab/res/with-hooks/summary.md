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
