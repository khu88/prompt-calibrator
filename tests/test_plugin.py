"""Check the plugin's file layout and run the declared hook without a host."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PluginTest(unittest.TestCase):
    def test_marketplace_points_to_the_bundled_plugin(self):
        metadata = ROOT / ".claude-plugin"
        catalog = json.loads((metadata / "marketplace.json").read_bytes())
        plugin = json.loads((metadata / "plugin.json").read_bytes())
        entry, = catalog["plugins"]
        name = plugin["name"]
        self.assertEqual(name, "prompt-calibrator")
        self.assertEqual(entry["name"], name)
        self.assertEqual(catalog["name"], name)
        self.assertEqual((ROOT / entry["source"]).resolve(), ROOT)
        self.assertEqual(entry.get("version", plugin["version"]), plugin["version"])
        self.assertTrue((ROOT / "skills" / name / "SKILL.md").is_file())
        self.assertTrue((ROOT / "agents/calibration-scout.md").is_file())

    @unittest.skipUnless(os.name == "posix", "Plugin command uses a POSIX shell")
    def test_prompt_hook_from_directory_with_spaces(self):
        event = "UserPromptSubmit"
        config = json.loads((ROOT / "hooks/hooks.json").read_bytes())
        group, = config["hooks"][event]
        hook, = group["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertEqual(hook["command"], 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/calibrate_gate.py"')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "local plugin"
            (root / "hooks").mkdir(parents=True)
            script = "hooks/calibrate_gate.py"
            shutil.copyfile(ROOT / script, root / script)
            env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(root))
            env.pop("PROMPT_CALIBRATOR_THRESHOLD", None)
            result = subprocess.run(
                ["sh", "-c", hook["command"]], cwd=temp, env=env, check=True,
                input=json.dumps({"hook_event_name": event, "prompt": "请部署到生产环境"}),
                capture_output=True, text=True, timeout=hook["timeout"],
            )
            self.assertEqual(result.stderr, "")
            self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["hookEventName"], event)


if __name__ == "__main__":
    unittest.main()
