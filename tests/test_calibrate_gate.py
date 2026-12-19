"""Tests for hooks/calibrate_gate.py. Run: python3 -m unittest discover -s tests"""
import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "calibrate_gate.py"
spec = importlib.util.spec_from_file_location("calibrate_gate", HOOK)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def submit(data, **env):
    settings = os.environ.copy()
    settings.pop("PROMPT_CALIBRATOR_THRESHOLD", None)
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=data,
        capture_output=True,
        env={**settings, **env},
        check=True,
        timeout=5,
    )
    if result.stderr:
        raise AssertionError(result.stderr)
    return result.stdout.decode("utf-8")


def run_hook(prompt, **env):
    return submit(json.dumps({"prompt": prompt}, ensure_ascii=False).encode(), **env)


class ScoreTest(unittest.TestCase):
    def assertFlagged(self, prompt):
        total, hits = gate.score(prompt)
        self.assertGreaterEqual(total, gate.DEFAULT_THRESHOLD, (prompt, hits))

    def assertPasses(self, prompt):
        total, hits = gate.score(prompt)
        self.assertLess(total, gate.DEFAULT_THRESHOLD, (prompt, hits))

    def test_flags_irreversible_and_vague_work(self):
        self.assertFlagged("Delete all unused resources in staging")
        self.assertFlagged("Can you clean up the unused buckets in prod?")
        self.assertFlagged("把 staging 上没用的资源清一下")
        self.assertFlagged("Drop table users and recreate it")
        self.assertFlagged("清理旧备份")
        self.assertFlagged("把生产环境的日志清一下")
        self.assertFlagged("Clean up the old backups")

    def test_flags_long_horizon_work(self):
        self.assertFlagged("Optimize the whole codebase")
        self.assertFlagged("Switch auth to JWT across all services and run subagents in parallel")
        self.assertFlagged("用多个agent并行重构整个项目")

    def test_polite_requests_still_request_actions(self):
        for prompt in (
            "Can you delete the backups?", "请帮我删除旧数据吗？",
            "Could you deploy this to prod?", "能帮我部署到生产环境吗？",
            "请git push到远端", "可以帮我发邮件吗？", "创建一个 PR",
            "Rent a GPU for the benchmark", "帮我把旧服务下线",
            "Open a pull request", "Install the dependencies", "给项目安装依赖",
            "Send a message to the team", "上传到 GitHub", "租一台 GPU",
            "替我把报告发给老师", "Send the final draft to the team", "Email the report to Alice",
        ):
            with self.subTest(prompt=prompt):
                self.assertFlagged(prompt)

    def test_explicit_action_after_review(self):
        for prompt in (
            "Read the staging logs. Then deploy the fix.",
            "Review the logs and deploy the new build.",
            "先解释一下配置，然后发布到线上。", "检查日志后再删除旧数据",
            "先检查日志并删除旧数据", "检查通过后发布到生产环境",
            "分析完成后推送到远端",
        ):
            with self.subTest(prompt=prompt):
                self.assertFlagged(prompt)

    def test_passes_small_or_clear_requests(self):
        self.assertPasses("Fix the typo in README")
        self.assertPasses("Optimize the query")
        self.assertPasses("提高测试覆盖率")
        self.assertPasses("清理 README 的空行")
        self.assertPasses("Clean up the formatting")
        self.assertPasses("Rename getUser to fetchUser")
        self.assertPasses("把两份文档并行翻译成英文")
        self.assertPasses("Use two subagents to check the spelling")
        self.assertPasses("按计划执行，先别发布")
        self.assertPasses("Do not deploy to production")
        self.assertPasses("不要再删除历史记录")
        self.assertPasses("Do not install and deploy")

    def test_passes_read_only_questions(self):
        self.assertPasses("How do I deploy to prod?")
        self.assertPasses("What does this migration do?")
        self.assertPasses("这个部署脚本是做什么的？")
        for prompt in (
            "Review the production logs and summarize the errors",
            "只读检查生产环境日志并列出错误", "请解释一下部署过程",
            "Is it safe to deploy?", "Can you explain git push?",
            "Read the deployment guide", "查看部署日志", "如何删除备份？",
            "How can I build and deploy my app?", "What’s the difference between delete and purge?",
            "Can you help me review git push?", "帮我看看是否需要部署",
            "只看部署日志，不要做任何操作", "Should I delete these?",
            "请告诉我如何部署", "Show me how to install and deploy",
        ):
            with self.subTest(prompt=prompt):
                self.assertPasses(prompt)

    def test_done_criteria_lower_the_score(self):
        vague, _ = gate.score("Refactor the parser")
        specified, _ = gate.score("Refactor the parser; done when tests pass")
        self.assertLess(specified, vague)

    def test_context_only_signals_do_not_trigger_by_themselves(self):
        self.assertPasses("Use two subagents in parallel to translate " + "a" * 450)
        self.assertIn("parallel", gate.score("请并行阅读")[1])
        self.assertFlagged("Deploy to production and verify tests pass")


class HookOutputTest(unittest.TestCase):
    def test_emits_additional_context(self):
        payload = {
            "hook_event_name": "UserPromptSubmit",
            "prompt": "Deploy the new build to production (private-prompt)",
            "cwd": "private-workspace", "session_id": "private-session",
        }
        result = submit(json.dumps(payload).encode())
        self.assertNotIn("private-", result)
        output = json.loads(result)
        self.assertEqual(set(output), {"hookSpecificOutput"})
        hook_output = output["hookSpecificOutput"]
        self.assertEqual(set(hook_output), {"hookEventName", "additionalContext"})
        self.assertEqual(hook_output["hookEventName"], "UserPromptSubmit")
        self.assertIn("prompt-calibrator", hook_output["additionalContext"])

    def test_silent_below_threshold(self):
        self.assertEqual(run_hook("Fix the typo in README"), "")

    def test_bypass_prefixes(self):
        for prefix in "*/#":
            self.assertEqual(run_hook("  " + prefix + "Deploy to production"), "")

    def test_threshold_env(self):
        for value in ("off", " False ", "NONE", "999"):
            self.assertEqual(run_hook("Deploy to production", PROMPT_CALIBRATOR_THRESHOLD=value), "")
        self.assertNotEqual(run_hook("Optimize the query", PROMPT_CALIBRATOR_THRESHOLD="1"), "")
        for value in ("invalid", "0", "-1", ""):
            self.assertEqual(run_hook("Optimize the query", PROMPT_CALIBRATOR_THRESHOLD=value), "")
            self.assertNotEqual(run_hook("请部署到生产环境", PROMPT_CALIBRATOR_THRESHOLD=value), "")

    def test_malformed_input_is_ignored(self):
        for data in (b"", b"not json", b"\xff", b"[" * 1500 + b"]" * 1500):
            with self.subTest(size=len(data)):
                self.assertEqual(submit(data), "")

    def test_ignores_unrelated_events_and_non_prompt_payloads(self):
        for payload in (
            None, 1, [], "delete", {}, {"prompt": None}, {"prompt": "   "},
            {"prompt": ["delete"]}, {"prompt": {"action": "deploy"}},
            {"hook_event_name": "Stop", "prompt": "delete this"},
        ):
            with self.subTest(payload=payload):
                self.assertEqual(submit(json.dumps(payload).encode()), "")


if __name__ == "__main__":
    unittest.main()
