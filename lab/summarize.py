"""Turn res/<label>/api.jsonl into a short table: what each subagent request carried.
Only markers are printed, not Claude Code's own prompt text."""
import json, sys, os
out = sys.argv[1]
rows = []
for line in open(os.path.join(out, "api.jsonl")):
    d = json.loads(line)
    if d["kind"] not in ("parent", "sub"):
        continue
    system = d["system"]
    msgs = " ".join(t for _, ts in d["msgs"] for t in ts)
    every = system + " " + msgs
    rows.append({
        "kind": "subagent" if d["kind"] == "sub" else "parent",
        "tools": len(d["tools"]),
        "claude_md": "Memory notes are claims" in every,
        "memory_md_index": "user's auto-memory" in every or "auto-memory" in system,
        "fact_line": "Fact: all our services" in msgs,
        "premises_block": "Premises:" in msgs,
        "subagentstart_text": "Premises in your task are labelled" in every,
        "hook_error_in_context": "hook error" in msgs,
    })
cols = list(rows[0].keys()) if rows else []
print("| " + " | ".join(cols) + " |")
print("|" + "---|" * len(cols))
for r in rows:
    print("| " + " | ".join(str(r[c]) for c in cols) + " |")
print()
print("exit code:", open(os.path.join(out, "rc")).read().strip())
log = os.path.join(out, "guard.log")
if os.path.exists(log):
    print("\nguard.log:\n```")
    print(open(log).read().rstrip())
    print("```")
