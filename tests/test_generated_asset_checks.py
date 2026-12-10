"""Check-mode regressions for all deterministic chart command-line entrypoints."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_evidence_radar as evidence  # noqa: E402
import generate_portfolio_overview as overview  # noqa: E402
import generate_topic_statistics as topics  # noqa: E402

GENERATORS = ((overview, "OUTPUT"), (topics, "OUTPUT_PATH"), (evidence, "OUTPUT_PATH"))


class TestGeneratedAssetChecks(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def invoke(self, module, output_name: str, output: Path, *arguments: str) -> tuple[int, str]:
        log = io.StringIO()
        with patch.object(module, output_name, output), \
                patch.object(sys, "argv", [module.__file__, *arguments]), redirect_stdout(log):
            result = module.main()
        return result, log.getvalue()

    def test_missing_check_does_not_create_asset_or_parent(self) -> None:
        for module, attribute in GENERATORS:
            with self.subTest(generator=module.__name__):
                path = self.root / module.__name__ / "missing.svg"
                code, log = self.invoke(module, attribute, path, "--check")
                self.assertEqual(code, 1)
                self.assertFalse(path.parent.exists())
                self.assertIn(f"python scripts/{module.__name__}.py", log)

    def test_default_generation_and_fresh_check_preserve_existing_behavior(self) -> None:
        for module, attribute in GENERATORS:
            with self.subTest(generator=module.__name__):
                path = self.root / module.__name__ / "chart.svg"
                self.assertEqual(self.invoke(module, attribute, path)[0], 0)
                before = path.read_bytes(), path.stat().st_mtime_ns
                self.assertEqual(self.invoke(module, attribute, path, "--check")[0], 0)
                self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)

    def test_stale_check_fails_without_repairing_the_chart(self) -> None:
        for module, attribute in GENERATORS:
            with self.subTest(generator=module.__name__):
                path = self.root / f"{module.__name__}.svg"
                path.write_bytes(b"<svg>old content</svg>\r\n")
                before = path.read_bytes(), path.stat().st_mtime_ns
                code, log = self.invoke(module, attribute, path, "--check")
                self.assertEqual(code, 1)
                self.assertIn("is stale", log)
                self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)

    def test_invalid_encoding_is_reported_without_replacing_the_chart(self) -> None:
        for module, attribute in GENERATORS:
            with self.subTest(generator=module.__name__):
                path = self.root / f"{module.__name__}.svg"
                path.write_bytes(b"\xff\xfe\xff")
                code, log = self.invoke(module, attribute, path, "--check")
                self.assertEqual(code, 1)
                self.assertIn("Cannot read", log)
                self.assertEqual(path.read_bytes(), b"\xff\xfe\xff")


if __name__ == "__main__":
    unittest.main()
