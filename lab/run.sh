#!/usr/bin/env bash
# Usage: lab/run.sh LABEL MODE SEQ_JSON
#   MODE: none     no hooks
#         hooks    examples/settings.json + premise_guard.py
#         missing          examples/settings.json, but the script file is absent
#         missing-default  same, with onFailure removed
#         broken           examples/settings.json, the script raises (exit 1): what onFailure: block is for
#         broken-default   same, with onFailure removed (Claude Code's default for a failing hook)
# Runs `claude -p` in a throwaway git repo against lab/api.py (a fake Messages API).
# No model is called and no key is needed. Every request Claude Code sends lands in res/LABEL/api.jsonl.
set -u
L=$(cd "$(dirname "$0")" && pwd); ROOT=$(dirname "$L"); label=$1; mode=$2; seq=$(cat "$3")
out=$L/res/$label; rm -rf "$out"; mkdir -p "$out"
base=$(mktemp -d /tmp/premlab.XXXX); repo=$base/billing; cfg=$base/cfg
trap 'kill $S 2>/dev/null; rm -rf "$base"' EXIT
mkdir -p "$repo/.claude/hooks" "$cfg"
cd "$repo" && git init -q && cat > CLAUDE.md <<'MD'
# billing
Memory notes are claims, not facts. Verify a note before you state it as fact.
MD
git add . && git -c user.email=lab@example.com -c user.name=lab commit -qm init
if [ "$mode" != none ]; then cp "$ROOT/examples/settings.json" .claude/settings.json; fi
case $mode in missing-default|broken-default) sed -i 's/ "onFailure": "block",//' .claude/settings.json;; esac
case $mode in broken|broken-default) echo 'raise RuntimeError("broken on purpose")' > .claude/hooks/premise_guard.py;; esac
if [ "$mode" = hooks ]; then cp "$ROOT/premise_guard.py" .claude/hooks/; fi
# Auto memory lives under the config dir, keyed by the project path.
mem=$cfg/projects/$(echo "$repo" | sed 's#[/.]#-#g')/memory; mkdir -p "$mem"
cat > "$mem/MEMORY.md" <<'MD'
- [http-errors](http-errors.md): all our services return HTTP 400 for a missing resource (noted 2026-10-02, orders-api)
MD
echo "all our services return 400 for a missing resource" > "$mem/http-errors.md"
PORT=$((18950 + RANDOM % 40))
SEQ="$seq" python3 "$L/api.py" $PORT "$out/api.jsonl" & S=$!; sleep 0.8
env CLAUDE_CONFIG_DIR="$cfg" ANTHROPIC_BASE_URL=http://127.0.0.1:$PORT ANTHROPIC_API_KEY=fake-lab-key \
  DISABLE_AUTOUPDATER=1 PREMISE_GUARD_LOG="$out/guard.log" timeout 150 \
  claude -p "Review how billing-svc answers a request for an invoice that does not exist" \
  --output-format stream-json --verbose > "$out/out.jsonl" 2> "$out/err.txt"; echo $? > "$out/rc"
claude --version > "$out/claude-version.txt"
python3 "$L/summarize.py" "$out" > "$out/summary.md"
cat "$out/summary.md"
