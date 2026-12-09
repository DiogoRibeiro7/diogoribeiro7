"""Exercise inventory growth and offline regeneration without live credentials."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import refresh_repository_inventory as inventory  # noqa: E402


class TestInventoryRefresh(unittest.TestCase):
    def setUp(self) -> None:
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.paths = {
            "LANGUAGES": root / "languages.json",
            "VISIBILITY": root / "visibility.json",
            "RADAR": root / "radar.svg",
            "STATISTICS": root / "STATISTICS.md",
        }
        stack.enter_context(patch.multiple(inventory, **self.paths))
        stack.enter_context(patch.object(inventory, "urlopen", side_effect=AssertionError("Unexpected network access")))
        self.languages = {
            "schema_version": 1,
            "captured_on": "2026-10-29",
            "source": "Synthetic inventory",
            "scope": "Test fixtures only",
            "public": {"Python": 8, "R": 3, "Rust": 2, "Go": 1, "C": 1, "TeX": 1, "Unclassified": 2},
            "private": {"Python": 4, "TypeScript": 1, "Unclassified": 1},
        }
        self.visibility = {
            "schema_version": 1,
            "captured_on": "2026-10-29",
            "source": "Synthetic inventory",
            "scope": "Test fixtures only",
            "visibility": {"public": 18, "private": 6},
            "archived": {"public": 2, "private": 0},
            "pagination": {"page_size": 100, "nonempty_pages": 1, "unique_repository_ids": 24, "next_page_empty": True},
        }
        self.paths["LANGUAGES"].write_text(json.dumps(self.languages), encoding="utf-8")
        self.paths["VISIBILITY"].write_text(json.dumps(self.visibility), encoding="utf-8")
        self.editorial = "A human-written explanation that must survive regeneration."
        self.template = "\n".join([
            "# Evidence", self.editorial,
            inventory.LANGUAGE_START, "old table", inventory.LANGUAGE_END,
            inventory.INVENTORY_START, "old summary", inventory.INVENTORY_END,
        ]) + "\n"
        self.paths["STATISTICS"].write_text(self.template, encoding="utf-8")
        self.run_command("generate")

    def run_command(self, command: str) -> None:
        with patch.object(sys, "argv", ["refresh_repository_inventory.py", command]):
            inventory.main()

    def read_outputs(self) -> dict[str, bytes]:
        return {name: path.read_bytes() for name, path in self.paths.items()}

    def test_growth_refresh_updates_every_inventory_surface(self) -> None:
        languages = copy.deepcopy(self.languages)
        visibility = copy.deepcopy(self.visibility)
        languages["public"]["Python"] += 13
        visibility["visibility"]["public"] += 13
        visibility["pagination"]["unique_repository_ids"] += 13
        languages["captured_on"] = visibility["captured_on"] = "2026-12-09"
        with patch.object(inventory, "collect_inventory", return_value=(languages, visibility)):
            self.run_command("refresh")

        self.run_command("check")
        self.assertEqual(json.loads(self.paths["LANGUAGES"].read_text()), languages)
        self.assertEqual(json.loads(self.paths["VISIBILITY"].read_text()), visibility)
        page = self.paths["STATISTICS"].read_text(encoding="utf-8")
        self.assertIn("| Python | 21 | 4 | **25** |", page)
        self.assertIn("| **Total** | **31** | **6** | **37** |", page)
        self.assertIn("Snapshot dated **2026-12-09**: **37** owned repositories", page)
        self.assertIn("across 37 owned public and private repositories", page)
        self.assertIn(self.editorial, page)
        self.assertIn("across 37 repositories", self.paths["RADAR"].read_text(encoding="utf-8"))

    def test_check_detects_stale_prose_even_when_radar_is_current(self) -> None:
        path = self.paths["STATISTICS"]
        path.write_text(path.read_text(encoding="utf-8").replace("**24**", "**999**"), encoding="utf-8")
        before = self.read_outputs()
        with self.assertRaisesRegex(SystemExit, "Statistics inventory is stale"):
            self.run_command("check")
        self.assertEqual(before, self.read_outputs())
        self.run_command("generate")
        self.run_command("check")

    def test_unchanged_refresh_preserves_snapshot_date_and_outputs(self) -> None:
        # Normalize JSON as a previous successful refresh would have written it.
        with patch.object(inventory, "collect_inventory", return_value=(self.languages, self.visibility)):
            self.run_command("refresh")
        before = self.read_outputs()
        languages = copy.deepcopy(self.languages)
        visibility = copy.deepcopy(self.visibility)
        languages["captured_on"] = visibility["captured_on"] = "2026-12-09"
        with patch.object(inventory, "collect_inventory", return_value=(languages, visibility)):
            self.run_command("refresh")
        self.assertEqual(before, self.read_outputs())

    def test_missing_markers_do_not_partially_write_refreshed_snapshots(self) -> None:
        self.paths["STATISTICS"].write_text("# Missing inventory markers\n", encoding="utf-8")
        before = self.read_outputs()
        with patch.object(inventory, "collect_inventory", return_value=(self.languages, self.visibility)):
            with self.assertRaisesRegex(ValueError, "Expected exactly one block"):
                self.run_command("refresh")
        self.assertEqual(before, self.read_outputs())

    def test_generate_is_idempotent(self) -> None:
        before = self.read_outputs()
        self.run_command("generate")
        self.assertEqual(before, self.read_outputs())

    def test_ranked_table_includes_other_languages_and_unclassified(self) -> None:
        page = self.paths["STATISTICS"].read_text(encoding="utf-8")
        expected = ["Python", "R", "Rust", "C", "Go", "TeX"]
        positions = [page.index(f"| {language} |") for language in expected]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("| Other / unclassified | 2 | 2 | **4** |", page)
        self.assertNotIn("| TypeScript |", page)


if __name__ == "__main__":
    unittest.main()
