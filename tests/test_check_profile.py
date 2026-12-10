"""Exercise the shared check runner with real subprocesses in isolated fixtures."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_profile import check_syntax, run_checks  # noqa: E402


class TestProfileCheckRunner(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "scripts").mkdir()
        (self.root / "tests").mkdir()

    def run_isolated(self, checks: tuple[tuple[str, ...], ...]) -> tuple[int, str]:
        log = io.StringIO()
        with redirect_stdout(log):
            code = run_checks(self.root, checks)
        return code, log.getvalue()

    def test_subprocess_uses_selected_root_interpreter_and_no_bytecode(self) -> None:
        (self.root / "scripts" / "helper.py").write_text("VALUE = 42\n", encoding="utf-8")
        (self.root / "scripts" / "probe.py").write_text(
            "import json, sys, helper\n"
            "from pathlib import Path\n"
            "Path('result.json').write_text(json.dumps({"
            "'root': str(Path.cwd()), 'python': sys.executable, 'value': helper.VALUE}))\n",
            encoding="utf-8",
        )
        code, _ = self.run_isolated((("scripts/probe.py",),))
        self.assertEqual(code, 0)
        result = json.loads((self.root / "result.json").read_text())
        self.assertEqual(Path(result["root"]).resolve(), self.root.resolve())
        self.assertEqual(result["python"], sys.executable)
        self.assertEqual(result["value"], 42)
        self.assertFalse((self.root / "scripts" / "__pycache__").exists())

    def test_failure_status_is_preserved_and_later_commands_do_not_run(self) -> None:
        code, log = self.run_isolated((
            ("-c", "raise SystemExit(7)"),
            ("-c", "from pathlib import Path; Path('unexpected').touch()"),
        ))
        self.assertEqual(code, 7)
        self.assertIn("exit 7", log)
        self.assertFalse((self.root / "unexpected").exists())
        self.assertNotIn("All offline profile checks passed", log)

    def test_syntax_error_stops_before_running_any_check(self) -> None:
        (self.root / "tests" / "broken.py").write_text("return 1\n", encoding="utf-8")
        code, log = self.run_isolated((("-c", "from pathlib import Path; Path('unexpected').touch()"),))
        self.assertEqual(code, 1)
        self.assertIn("broken.py:1", log)
        self.assertFalse((self.root / "unexpected").exists())

    def test_syntax_validation_does_not_execute_modules_or_write_bytecode(self) -> None:
        (self.root / "scripts" / "example.py").write_text(
            "raise RuntimeError('This module must not execute')\n", encoding="utf-8"
        )
        self.assertTrue(check_syntax(self.root))
        self.assertFalse((self.root / "scripts" / "__pycache__").exists())


if __name__ == "__main__":
    unittest.main()
