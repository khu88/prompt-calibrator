"""Exercise the packaging CLI in a temporary source tree with no Git metadata."""
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "SKILL.md",
    "references/brief-template.md",
    "references/examples.md",
    "references/gap-checklist.md",
    "references/question-design.md",
    "LICENSE",
)


class PackageTest(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.script = self.root / "scripts" / "package_skill.py"
        self.skill = self.root / "skills" / "prompt-calibrator"
        self.manifest = self.root / ".claude-plugin" / "plugin.json"
        self.output = self.root / "dist" / "prompt-calibrator-2.3.4.zip"
        self.script.parent.mkdir()
        self.manifest.parent.mkdir()
        self.manifest.write_text(json.dumps({"version": "2.3.4"}))
        shutil.copyfile(ROOT / "scripts" / self.script.name, self.script)
        (self.skill / "references").mkdir(parents=True)
        for name in FILES:
            path = self.root / name if name == "LICENSE" else self.skill / name
            path.write_text(f"Sample content for {name} ✓\n", encoding="utf-8")

    def run_cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(self.script), *args], cwd=self.root / "scripts",
            capture_output=True, text=True, timeout=10,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
        return result

    def test_repository_bundle_matches_current_skill_and_license(self):
        target = self.root / "repository.zip"
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "package_skill.py"), "--output", str(target)],
            check=True, capture_output=True, timeout=10,
        )
        with zipfile.ZipFile(target) as archive:
            self.assertCountEqual(archive.namelist(), ["prompt-calibrator/" + f for f in FILES])
            for name in FILES:
                source = ROOT / name if name == "LICENSE" else ROOT / "skills" / "prompt-calibrator" / name
                self.assertEqual(archive.read("prompt-calibrator/" + name), source.read_bytes())

    def test_current_sources_only_and_reproducible(self):
        (self.skill / "SKILL.md").write_text("New working copy", encoding="utf-8")
        for extra in (".env", "notes.md", "references/private.md", "SKILL.md~"):
            (self.skill / extra).write_text("private")
        self.run_cli()
        with zipfile.ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertCountEqual(archive.namelist(), ["prompt-calibrator/" + f for f in FILES])
            for name in FILES:
                source = self.root / name if name == "LICENSE" else self.skill / name
                self.assertEqual(archive.read("prompt-calibrator/" + name), source.read_bytes())
        os.utime(self.skill / "SKILL.md", (1234567890, 1234567890))
        other = self.script.parent / "second build.zip"
        self.run_cli("--output", other.name)
        self.assertEqual(other.read_bytes(), self.output.read_bytes())

    def test_repeat_keeps_existing_archive_and_changed_sources_require_new_path(self):
        self.run_cli()
        original = self.output.read_bytes()
        os.utime(self.output, (1234567890, 1234567890))
        self.run_cli()
        self.assertEqual(self.output.stat().st_mtime, 1234567890)
        (self.skill / "SKILL.md").write_text("updated")
        self.assertIn("--output", self.run_cli(success=False).stderr)
        self.assertEqual(self.output.read_bytes(), original)
        self.run_cli("--output", "new.zip")
        with zipfile.ZipFile(self.script.parent / "new.zip") as archive:
            self.assertEqual(archive.read("prompt-calibrator/SKILL.md"), b"updated")

    def test_linked_input_file_or_directory_is_rejected(self):
        for name in ("SKILL.md", "references", "LICENSE", ".claude-plugin"):
            with self.subTest(name=name):
                path = (self.root if name in ("LICENSE", ".claude-plugin") else self.skill) / name
                actual = path.rename(path.with_name(name + ".elsewhere"))
                path.symlink_to(actual, target_is_directory=actual.is_dir())
                try:
                    self.assertIn("symbolic link", self.run_cli(success=False).stderr)
                    self.assertFalse(self.output.exists())
                finally:
                    path.unlink()
                    actual.rename(path)

    def test_output_redirects_and_unsafe_version_are_rejected(self):
        outside = self.root / "elsewhere"
        outside.mkdir()
        self.output.parent.symlink_to(outside, target_is_directory=True)
        self.assertIn("symbolic link", self.run_cli(success=False).stderr)
        self.assertEqual(list(outside.iterdir()), [])
        target = self.script.parent / "out.zip"
        target.symlink_to(outside / "other.zip")
        self.assertIn("symbolic link", self.run_cli("--output", target.name, success=False).stderr)
        self.assertFalse((outside / "other.zip").exists())
        self.manifest.write_text(json.dumps({"version": "1/../../escape"}))
        self.assertIn("version", self.run_cli(success=False).stderr)

    def test_missing_source_leaves_no_partial_archive(self):
        (self.skill / "references" / "examples.md").unlink()
        self.run_cli(success=False)
        self.assertFalse(self.output.exists())

    def test_interrupted_write_can_retry_and_never_cleans_up_replacements(self):
        package = runpy.run_path(str(self.script))["package"]
        original_open = Path.open

        def fail_after_partial_write(path, *args, **kwargs):
            stream = original_open(path, *args, **kwargs)
            if path == self.output and "x" in stream.mode:
                write = stream.write

                def interrupted(data):
                    write(data[:7])
                    stream.close()
                    if replacement:
                        path.rename(path.with_suffix(".partial"))
                        path.symlink_to(replacement)
                    raise OSError("Simulated disk failure")

                stream.write = interrupted
            return stream

        replacement = None
        with patch.object(Path, "open", fail_after_partial_write):
            with self.assertRaisesRegex(OSError, "Simulated"):
                package(None)
        self.assertFalse(self.output.exists())
        self.run_cli()
        with zipfile.ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())

        replacement = self.output.rename(self.root / "existing.zip")
        saved = replacement.read_bytes()
        with patch.object(Path, "open", fail_after_partial_write):
            with self.assertRaisesRegex(OSError, "Simulated"):
                package(None)
        self.assertTrue(self.output.is_symlink())
        self.assertEqual(replacement.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
