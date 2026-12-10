"""Reject ambiguous live evidence using offline API response fixtures."""

from __future__ import annotations

import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_external_inventory as inventory  # noqa: E402


class TestExternalEvidence(unittest.TestCase):
    def setUp(self) -> None:
        self.package = {
            "info": {"name": "friendly-bard", "version": "1.0.0"},
            "urls": [{
                "filename": "friendly_bard-1.0.0-py3-none-any.whl",
                "url": "https://files.pythonhosted.org/packages/example.whl",
            }],
        }

    def github(self, metadata: object) -> str | None:
        with patch.object(inventory, "get", return_value=(200, json.dumps(metadata).encode())):
            return inventory.check_repository_public("example", ("page:README.md",))

    def gitlab(self, metadata: object) -> str | None:
        with patch.object(inventory, "get", return_value=(200, json.dumps(metadata).encode())):
            return inventory.check_gitlab_repository_public("example", ("page:METHODS.md",))

    def pypi(self, metadata: object) -> str | None:
        with patch.object(inventory, "get", return_value=(200, json.dumps(metadata).encode())):
            return inventory.check_pypi_package("friendly-bard")

    def test_explicit_public_github_metadata_passes(self) -> None:
        self.assertIsNone(self.github({"private": False}))
        self.assertIsNone(self.github({"private": False, "visibility": "public"}))

    def test_github_missing_or_non_boolean_visibility_cannot_pass(self) -> None:
        for metadata in ({}, {"private": None}, {"private": 0}, {"private": 1}, {"private": "false"}, {"private": []}):
            with self.subTest(metadata=metadata):
                error = self.github(metadata)
                self.assertIsNotNone(error)
                self.assertIn("invalid visibility", error)
                self.assertIn("page:README.md", error)

    def test_github_private_or_contradictory_visibility_is_rejected(self) -> None:
        self.assertIn("private repository", self.github({"private": True}))
        for visibility in ("private", "internal", None, "unknown"):
            with self.subTest(visibility=visibility):
                self.assertIsNotNone(self.github({"private": False, "visibility": visibility}))

    def test_gitlab_requires_explicit_public_visibility(self) -> None:
        self.assertIsNone(self.gitlab({"visibility": "public"}))
        for metadata in ({}, {"visibility": "private"}, {"visibility": "internal"}, {"visibility": None}, {"visibility": True}):
            with self.subTest(metadata=metadata):
                error = self.gitlab(metadata)
                self.assertIsNotNone(error)
                self.assertIn("page:METHODS.md", error)

    def test_non_object_json_is_a_contextual_error_for_every_service(self) -> None:
        for metadata in (None, [], "text", 42, False):
            for check in (self.github, self.gitlab, self.pypi):
                with self.subTest(metadata=metadata, service=check.__name__):
                    error = check(metadata)
                    self.assertIsNotNone(error)
                    self.assertIn("JSON object", error)

    def test_invalid_json_and_encoding_do_not_crash_audits(self) -> None:
        checks = (
            lambda: inventory.check_repository_public("example", ("README.md",)),
            lambda: inventory.check_gitlab_repository_public("example", ("METHODS.md",)),
            lambda: inventory.check_pypi_package("friendly-bard"),
        )
        for payload in (b"", b"<html>unavailable</html>", b"\xff"):
            for check in checks:
                with self.subTest(payload=payload):
                    with patch.object(inventory, "get", return_value=(200, payload)):
                        self.assertIn("not valid JSON", check())

    def test_non_success_status_is_not_valid_evidence(self) -> None:
        with patch.object(inventory, "get", return_value=(503, b'{}')):
            self.assertIn("503", inventory.check_repository_public("example", ("README.md",)))
            self.assertIn("503", inventory.check_gitlab_repository_public("example", ("METHODS.md",)))
            self.assertIn("503", inventory.check_pypi_package("friendly-bard"))

    def test_transport_failure_retains_the_requested_resource_context(self) -> None:
        with patch.object(inventory, "get", side_effect=RuntimeError("request failed")):
            self.assertIn("example (README.md)", inventory.check_repository_public("example", ("README.md",)))
            self.assertIn("example (METHODS.md)", inventory.check_gitlab_repository_public("example", ("METHODS.md",)))
            self.assertIn("friendly-bard", inventory.check_pypi_package("friendly-bard"))

    def test_released_package_passes_without_deprecated_releases_field(self) -> None:
        self.assertNotIn("releases", self.package)
        self.assertIsNone(self.pypi(self.package))

    def test_equivalent_package_names_are_normalized(self) -> None:
        for name in ("Friendly_Bard", "friendly.bard", "FRIENDLY--BARD", "Friendly-._.-Bard"):
            with self.subTest(name=name):
                self.package["info"]["name"] = name
                self.assertIsNone(self.pypi(self.package))

    def test_wrong_package_identity_is_rejected(self) -> None:
        self.package["info"]["name"] = "different-project"
        self.assertIn("identity", self.pypi(self.package))

    def test_project_and_release_metadata_must_be_present(self) -> None:
        for info in (None, [], {}, {"name": "friendly-bard"}, {"name": "friendly-bard", "version": " "}, {"name": 42, "version": "1.0"}):
            with self.subTest(info=info):
                self.package["info"] = info
                self.assertIsNotNone(self.pypi(self.package))

    def test_registered_name_without_distribution_files_does_not_count(self) -> None:
        for files in (None, [], {}):
            with self.subTest(files=files):
                self.package["urls"] = files
                self.assertIn("no published distribution files", self.pypi(self.package))

    def test_incomplete_distribution_records_are_rejected(self) -> None:
        for artifact in (None, {}, {"filename": ""}, {"filename": "example.whl", "url": None}):
            with self.subTest(artifact=artifact):
                self.package["urls"] = [artifact]
                self.assertIn("invalid distribution metadata", self.pypi(self.package))

    def test_invalid_distribution_urls_are_rejected(self) -> None:
        for url in ("", "http://example.com/file.whl", "https:///file.whl", "https://example.com", "https://[invalid"):
            with self.subTest(url=url):
                self.package["urls"][0]["url"] = url
                self.assertIn("invalid distribution URL", self.pypi(self.package))

    def test_one_valid_file_does_not_hide_another_invalid_record(self) -> None:
        self.package["urls"].append({"filename": "incomplete.whl"})
        self.assertIn("invalid distribution metadata", self.pypi(self.package))

    def test_yanked_release_still_proves_publication(self) -> None:
        self.package["urls"][0]["yanked"] = True
        self.assertIsNone(self.pypi(self.package))

    def test_main_reports_all_bad_resources_without_a_false_success(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "portfolio.json"
            manifest.write_text(json.dumps({
                "projects": [{"repo": "example", "pypi": "friendly-bard"}],
            }), encoding="utf-8")
            (root / "README.md").write_text(
                "[example](https://gitlab.com/DiogoRibeiro7/gitlab-example)\n", encoding="utf-8"
            )
            unpublished = copy.deepcopy(self.package)
            unpublished["urls"] = []

            def response(url: str) -> tuple[int, bytes]:
                if url.startswith("https://pypi.org/"):
                    return 200, json.dumps(unpublished).encode()
                if url.startswith(inventory.GITHUB_API_PREFIX):
                    return 200, b'{}'
                return 200, b'not JSON'

            log = io.StringIO()
            with patch.object(inventory, "ROOT", root), patch.object(inventory, "MANIFEST", manifest), \
                    patch.object(inventory, "get", side_effect=response), redirect_stdout(log):
                self.assertEqual(inventory.main(), 1)
            output = log.getvalue()
            self.assertEqual(output.count("ERROR:"), 3)
            self.assertIn("friendly-bard", output)
            self.assertIn("manifest:projects", output)
            self.assertIn("gitlab-example", output)
            self.assertNotIn("resolve publicly", output)


if __name__ == "__main__":
    unittest.main()
