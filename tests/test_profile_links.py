"""Regression checks for portable links and automatically discovered profile pages."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_external_inventory as inventory  # noqa: E402
import profile_maintenance as maintenance  # noqa: E402
from profile_links import check_local_links, public_pages, references  # noqa: E402


class TestProfileLinks(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.write("README.md", "# Profile\n")
        self.write("assets/chart.svg", "<svg/>\n")
        self.write("docs/Guide (v1).md", "# Guide\n")

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_discovers_all_root_pages_but_not_nested_examples_or_directories(self) -> None:
        self.write("RUST.md", "# Rust\n")
        self.write("SYSTEMS.md", "# Systems\n")
        (self.root / "directory.md").mkdir()
        self.assertEqual([page.name for page in public_pages(self.root)], ["README.md", "RUST.md", "SYSTEMS.md"])

    def test_inline_reference_and_html_targets_resolve(self) -> None:
        self.write("README.md", '\n'.join([
            '[guide](docs/Guide%20(v1).md#guide "Read this")',
            '[guide](<docs/Guide (v1).md>)',
            '[guide](docs/Guide%20\\(v1\\).md)',
            '[reference]: <docs/Guide (v1).md> "Guide"',
            '[![chart](assets/chart.svg)](docs/Guide%20(v1).md)',
            '<a href="docs/Guide%20(v1).md"><img src="assets/chart.svg" /></a>',
        ]))
        self.assertEqual(check_local_links(self.root), [])

    def test_new_page_missing_image_has_page_and_line_diagnostic(self) -> None:
        self.write("NEW.md", '# New page\n\n<img src="assets/missing.svg">\n')
        errors = check_local_links(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("NEW.md:3: assets/missing.svg", errors[0])

    def test_nested_linked_image_checks_both_destinations(self) -> None:
        self.write("README.md", '[![preview](missing.svg)](MISSING.md)\n')
        errors = check_local_links(self.root)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("missing.svg" in error for error in errors))
        self.assertTrue(any("MISSING.md" in error for error in errors))

    def test_main_branch_links_use_proposed_files_instead_of_the_network(self) -> None:
        self.write("README.md", '\n'.join([
            '[valid](https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/README.md)',
            '[missing](https://github.com/diogoribeiro7/DiogoRibeiro7/blob/main/REMOVED.md)',
            '[directory](https://github.com/DiogoRibeiro7/diogoribeiro7/tree/main/assets)',
        ]))
        errors = check_local_links(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("REMOVED.md", errors[0])

    def test_filename_case_is_checked_on_every_platform(self) -> None:
        self.write("README.md", '[wrong case](readme.md)\n')
        errors = check_local_links(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("filename case", errors[0])

    def test_comments_and_code_examples_are_not_links(self) -> None:
        self.write("README.md", '\n'.join([
            '# Profile',
            '<!-- [hidden](MISSING.md) -->',
            '`[example](MISSING.md)`',
            '````markdown',
            '[example](MISSING.md)',
            '```',
            '<img src="missing.svg">',
            '````',
            '~~~markdown',
            '[example](MISSING.md)',
            '~~~',
            '[valid](README.md)',
        ]))
        self.assertEqual(check_local_links(self.root), [])

    def test_reference_definition_and_html_entities(self) -> None:
        self.write("assets/a&b.svg", "<svg/>\n")
        self.write("README.md", '<img src="assets/a&amp;b.svg">\n[reference]: MISSING.md "Title"\n')
        errors = check_local_links(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("README.md:2: MISSING.md", errors[0])

    def test_external_links_other_refs_and_fragments_are_outside_offline_scope(self) -> None:
        self.write("README.md", '\n'.join([
            '[email](mailto:example@example.com)',
            '[remote](https://example.com/unknown)',
            '[remote](//example.com/unknown)',
            '[history](https://github.com/DiogoRibeiro7/diogoribeiro7/blob/old/REMOVED.md)',
            '[section](#profile)',
            '[query](README.md?view=1#profile)',
        ]))
        self.assertEqual(check_local_links(self.root), [])

    def test_link_cannot_depend_on_a_file_outside_the_repository(self) -> None:
        self.write("README.md", '[outside](../outside.md)\n')
        self.assertIn("leaves repository", check_local_links(self.root)[0])

    def test_malformed_url_produces_diagnostic(self) -> None:
        self.write("README.md", '<a href="https://[invalid">invalid</a>\n')
        self.assertIn("invalid link", check_local_links(self.root)[0])

    def test_code_mask_preserves_diagnostic_lines(self) -> None:
        self.assertEqual(references('```md\n[hidden](a)\n```\n[visible](b)\n'), [(4, 'b')])

    def test_external_audit_includes_new_pages_and_deduplicates_context(self) -> None:
        self.write("RUST.md", '\n'.join([
            '[one](https://github.com/DiogoRibeiro7/new-rust-library)',
            '[again](https://github.com/DiogoRibeiro7/new-rust-library)',
            '[gitlab](https://gitlab.com/DiogoRibeiro7/new-library)',
        ]))
        self.write("SYSTEMS.md", '[same](https://github.com/DiogoRibeiro7/new-rust-library)\n')
        with patch.object(inventory, "ROOT", self.root):
            self.assertEqual(inventory.linked_repositories(), {"new-rust-library": ("RUST.md", "SYSTEMS.md")})
            self.assertEqual(inventory.linked_gitlab_repositories(), {"new-library": ("RUST.md",)})

    def test_missing_required_pages_fail_before_reading_them(self) -> None:
        manifest = maintenance.load_manifest()
        with patch.object(maintenance, "ROOT", self.root):
            errors = maintenance.check(manifest)
        self.assertIn("required profile page missing: FEATURED.md", errors)
        self.assertIn("required profile page missing: OUTPUTS.md", errors)

    def test_required_page_cannot_be_a_directory(self) -> None:
        manifest = maintenance.load_manifest()
        (self.root / "OUTPUTS.md").mkdir()
        with patch.object(maintenance, "ROOT", self.root):
            errors = maintenance.check(manifest)
        self.assertIn("required profile page missing: OUTPUTS.md", errors)


if __name__ == "__main__":
    unittest.main()
