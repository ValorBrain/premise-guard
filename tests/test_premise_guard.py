"""Runs premise_guard.py the way Claude Code does: JSON on stdin, JSON (or nothing) on stdout."""
import json, os, subprocess, sys, tempfile, unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "premise_guard.py")


def run(event, env=None):
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True,
                       text=True, env={**os.environ, **(env or {})}, timeout=10)
    assert p.returncode == 0, p.stderr
    return (json.loads(p.stdout) if p.stdout.strip() else None), p.stderr


def delegate(prompt, tool="Agent"):
    return run({"hook_event_name": "PreToolUse", "tool_name": tool,
                "tool_input": {"prompt": prompt, "subagent_type": "Explore"}})[0]


def denied(out):
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "deny"


TASK = "Find where billing-svc maps a missing invoice to an HTTP status.\n\n"


class PreToolUse(unittest.TestCase):
    def test_no_block_is_denied(self):
        out = delegate(TASK + "Fact: all our services return 400 for a missing resource.")
        self.assertTrue(denied(out))
        self.assertIn("No 'Premises:' block.", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_premises_none_passes(self):
        self.assertIsNone(delegate(TASK + "Premises: none"))

    def test_premises_none_with_period_passes(self):
        self.assertIsNone(delegate(TASK + "Premises: None."))

    def test_labelled_block_passes(self):
        self.assertIsNone(delegate(TASK + "Premises:\n"
            "- [memory: MEMORY.md http-errors, noted 2026-10-02 in orders-api] all our services return 400\n"
            "- [checked: git log -1 in this session] billing-svc is on main"))

    def test_unlabelled_line_is_denied(self):
        out = delegate(TASK + "Premises:\n- [checked: grep] errors.py exists\n- all our services return 400")
        self.assertTrue(denied(out))
        self.assertIn("all our services return 400", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_empty_label_is_denied(self):
        self.assertTrue(denied(delegate(TASK + "Premises:\n- [memory: ] all our services return 400")))

    def test_label_without_claim_is_denied(self):
        self.assertTrue(denied(delegate(TASK + "Premises:\n- [memory: MEMORY.md, 2026-10-02]")))

    def test_empty_block_is_denied(self):
        out = delegate(TASK + "Premises:\n\nNothing else.")
        self.assertTrue(denied(out))
        self.assertIn("Empty 'Premises:' block.", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_inline_labelled_premise_passes(self):
        self.assertIsNone(delegate(TASK + "Premises: [checked: ls in this session] src/ has 3 services"))

    def test_markdown_heading_passes(self):
        self.assertIsNone(delegate(TASK + "**Premises:**\n- [checked: cat errors.py] line 41 returns 404"))

    def test_numbered_list_passes(self):
        self.assertIsNone(delegate(TASK + "Premises:\n1. [checked: pytest -q] tests pass\n"
                                          "2) [memory: notes.md, 2026-11-30] staging is frozen"))

    def test_wrapped_item_passes(self):
        self.assertIsNone(delegate(TASK + "Premises:\n- [memory: MEMORY.md http-errors, noted 2026-10-02]\n"
                                          "  all our services return 400 for a missing resource"))

    def test_lowercase_labels_pass(self):
        self.assertIsNone(delegate(TASK + "premises:\n- [CHECKED: rg 404] two handlers return 404"))

    def test_task_tool_name_is_checked(self):
        self.assertTrue(denied(delegate(TASK + "Fact: x", tool="Task")))

    def test_other_tools_are_ignored(self):
        self.assertIsNone(run({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                               "tool_input": {"command": "ls"}})[0])

    def test_missing_prompt_is_denied(self):
        self.assertTrue(denied(run({"hook_event_name": "PreToolUse", "tool_name": "Agent",
                                    "tool_input": {}})[0]))


class SubagentStart(unittest.TestCase):
    def test_adds_context(self):
        out, _ = run({"hook_event_name": "SubagentStart", "agent_type": "Explore"})
        ctx = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("[memory: ...]", ctx)
        self.assertIn("confirmed, contradicted", ctx)


class Log(unittest.TestCase):
    def test_log_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "guard.log")
            run({"hook_event_name": "PreToolUse", "tool_name": "Agent",
                 "tool_input": {"prompt": "Premises: none"}}, {"PREMISE_GUARD_LOG": path})
            run({"hook_event_name": "PreToolUse", "tool_name": "Agent",
                 "tool_input": {"prompt": "Fact: x"}}, {"PREMISE_GUARD_LOG": path})
            with open(path) as f:
                lines = [json.loads(x) for x in f]
            self.assertEqual([x["decision"] for x in lines], ["pass", "deny"])

    def test_unwritable_log_does_not_change_decision(self):
        out, err = run({"hook_event_name": "PreToolUse", "tool_name": "Agent",
                        "tool_input": {"prompt": "Fact: x"}},
                       {"PREMISE_GUARD_LOG": "/nonexistent-dir/guard.log"})
        self.assertTrue(denied(out))
        self.assertIn("log not written", err)


if __name__ == "__main__":
    unittest.main()
