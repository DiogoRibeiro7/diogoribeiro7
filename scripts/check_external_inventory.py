from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

from profile_links import public_pages

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "portfolio.json"
USER_AGENT = "diogoribeiro7-profile-integrity/1.0"
GITHUB_API_PREFIX = "https://api.github.com/"
GITLAB_API_PREFIX = "https://gitlab.com/api/v4/"
OWNER = "DiogoRibeiro7"
REPOSITORY_LINK_PATTERN = re.compile(
    rf"https://github\.com/{re.escape(OWNER)}/([A-Za-z0-9_.-]+)"
)
GITLAB_LINK_PATTERN = re.compile(
    rf"https://gitlab\.com/{re.escape(OWNER)}/([A-Za-z0-9_.-]+)"
)


def request_headers(url: str) -> dict[str, str]:
    """Build request headers, authenticating GitHub API calls when possible."""
    headers = {"User-Agent": USER_AGENT}
    token = os.environ.get("GITHUB_TOKEN")

    if url.startswith(GITHUB_API_PREFIX):
        headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        if token:
            headers["Authorization"] = f"Bearer {token}"

    return headers


def get(url: str, attempts: int = 3) -> tuple[int, bytes]:
    """Fetch public metadata with bounded retries for transient failures.

    A genuine 404 is a content error, not a temporary outage. Rate limits and
    server failures are retried; authentication and other client errors fail fast.
    """
    if attempts < 1:
        raise ValueError("attempts must be at least one")

    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=request_headers(url))
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            retryable = exc.code in {408, 429, 500, 502, 503, 504}
            if exc.code == 403:
                retryable = (
                    exc.headers.get("X-RateLimit-Remaining") == "0"
                    or bool(exc.headers.get("Retry-After"))
                )
            if not retryable:
                raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc

        if attempt + 1 < attempts:
            # Exponential backoff stays bounded. Retry-After is honoured when
            # supplied as a numeric delay; avoid sleeping until the rate reset.
            delay = min(2.0 * (2 ** attempt), 16.0)
            if isinstance(last_error, urllib.error.HTTPError):
                retry_after = last_error.headers.get("Retry-After")
                if retry_after and retry_after.isdecimal():
                    delay = min(max(delay, float(retry_after)), 60.0)
            time.sleep(delay)

    raise RuntimeError(
        f"request failed after {attempts} attempts: {url}: {last_error}"
    ) from last_error


def linked_repositories() -> dict[str, tuple[str, ...]]:
    """Return same-owner repositories linked from reviewer-facing Markdown pages."""
    pages_by_repo: dict[str, list[str]] = {}

    for page in public_pages(ROOT):
        text = page.read_text(encoding="utf-8")
        for repo in REPOSITORY_LINK_PATTERN.findall(text):
            pages_by_repo.setdefault(repo, []).append(page.name)

    return {
        repo: tuple(dict.fromkeys(pages))
        for repo, pages in sorted(pages_by_repo.items())
    }


def linked_gitlab_repositories() -> dict[str, tuple[str, ...]]:
    """Return same-owner GitLab repositories linked from public Markdown pages."""
    pages_by_repo: dict[str, list[str]] = {}

    for page in public_pages(ROOT):
        text = page.read_text(encoding="utf-8")
        for repo in GITLAB_LINK_PATTERN.findall(text):
            pages_by_repo.setdefault(repo, []).append(page.name)

    return {
        repo: tuple(dict.fromkeys(pages))
        for repo, pages in sorted(pages_by_repo.items())
    }


def manifest_deep_links(manifest: dict) -> list[tuple[str, str, str, tuple[str, ...]]]:
    """Return unique repository ref/path links used by generated public pages."""
    labels_by_link: dict[tuple[str, str, str], list[str]] = {}

    for collection in ("outputs", "case_studies"):
        for item in manifest.get(collection, []):
            path = item.get("path")
            if not path:
                continue
            repo = item["repo"]
            ref = item.get("ref", "main")
            key = (repo, ref, path)
            label = f'{collection}:{item.get("title", repo)}'
            labels_by_link.setdefault(key, []).append(label)

    return [
        (repo, ref, path, tuple(labels))
        for (repo, ref, path), labels in labels_by_link.items()
    ]


def get_metadata(url: str) -> dict:
    """Require a successful JSON object before interpreting evidence fields."""
    status, payload = get(url)
    if status != 200:
        raise ValueError(f"HTTP {status}")
    try:
        metadata = json.loads(payload)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("response is not valid JSON") from exc
    if not isinstance(metadata, dict):
        raise ValueError("response must be a JSON object")
    return metadata


def check_repository_public(repo: str, contexts: tuple[str, ...]) -> str | None:
    """Verify that a referenced repository exists and is publicly inspectable."""
    url = f"https://api.github.com/repos/{OWNER}/{repo}"
    context = ", ".join(contexts)

    try:
        metadata = get_metadata(url)
    except Exception as exc:
        return f"GitHub repository unavailable: {repo} ({context}): {exc}"

    if type(metadata.get("private")) is not bool:
        return f"GitHub repository has invalid visibility metadata: {repo} ({context})"
    if metadata["private"]:
        return f"public profile exposes a private repository: {repo} ({context})"
    if "visibility" in metadata and metadata["visibility"] != "public":
        return f"GitHub repository is not confirmed public: {repo} ({context})"
    return None


def check_gitlab_repository_public(repo: str, contexts: tuple[str, ...]) -> str | None:
    """Verify that a linked GitLab repository is publicly visible."""
    encoded = quote(f"{OWNER}/{repo}", safe="")
    url = f"{GITLAB_API_PREFIX}projects/{encoded}"
    context = ", ".join(contexts)

    try:
        metadata = get_metadata(url)
    except Exception as exc:
        return f"GitLab repository unavailable: {repo} ({context}): {exc}"

    if metadata.get("visibility") != "public":
        return f"GitLab repository is not public: {repo} ({context})"
    return None


def check_pypi_package(package: str) -> str | None:
    """Confirm package identity and uploaded files for PyPI's reported release.

    The non-deprecated ``urls`` field describes the reported release's files.
    This verifies metadata, not installation or the contents of downloaded files.
    """
    url = f"https://pypi.org/pypi/{quote(package, safe='')}/json"
    try:
        metadata = get_metadata(url)
    except Exception as exc:
        return f"PyPI package unavailable: {package}: {exc}"

    info = metadata.get("info")
    if not isinstance(info, dict):
        return f"PyPI package has invalid project metadata: {package}"
    canonical = info.get("name")
    if not isinstance(canonical, str) or not canonical:
        return f"PyPI package has no canonical name: {package}"
    # PyPA normalization treats runs of hyphens, underscores and dots equally.
    if re.sub(r"[-_.]+", "-", canonical).lower() != re.sub(r"[-_.]+", "-", package).lower():
        return f"PyPI package identity does not match the requested project: {package}"
    version = info.get("version")
    if not isinstance(version, str) or not version.strip():
        return f"PyPI package has no release version: {package}"

    files = metadata.get("urls")
    if not isinstance(files, list) or not files:
        return f"PyPI package has no published distribution files: {package}"
    for artifact in files:
        if not isinstance(artifact, dict):
            return f"PyPI package has invalid distribution metadata: {package}"
        filename = artifact.get("filename")
        download_url = artifact.get("url")
        if not isinstance(filename, str) or not filename.strip() or not isinstance(download_url, str):
            return f"PyPI package has invalid distribution metadata: {package}"
        try:
            parsed = urlsplit(download_url)
        except ValueError:
            return f"PyPI package has an invalid distribution URL: {package}"
        if parsed.scheme != "https" or not parsed.netloc or not parsed.path.strip("/"):
            return f"PyPI package has an invalid distribution URL: {package}"
    return None


def check_deep_link(
    repo: str,
    ref: str,
    path: str,
    labels: tuple[str, ...],
) -> str | None:
    """Verify that a manifest-backed GitHub ref/path resolves publicly."""
    encoded_path = quote(path, safe="/")
    encoded_ref = quote(ref, safe="")
    url = (
        f"https://api.github.com/repos/{OWNER}/{repo}/contents/"
        f"{encoded_path}?ref={encoded_ref}"
    )
    context = ", ".join(labels)

    try:
        status, _ = get(url)
    except Exception as exc:
        return (
            f"manifest deep link unavailable: {repo}@{ref}/{path} "
            f"({context}): {exc}"
        )

    if status != 200:
        return (
            f"manifest deep link unavailable ({status}): "
            f"{repo}@{ref}/{path} ({context})"
        )
    return None


def main() -> int:
    """Verify public repositories, packages, and manifest-backed deep links."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors: list[str] = []
    contexts_by_repo: dict[str, list[str]] = {}

    for project in manifest["projects"]:
        repo = project["repo"]
        contexts_by_repo.setdefault(repo, []).append("manifest:projects")
        if "featured" in project:
            errors.append(
                f"legacy featured field is not allowed in project metadata: {repo}; "
                "FEATURED.md is the sole Featured source of truth"
            )

        package = project.get("pypi")
        if package:
            error = check_pypi_package(package)
            if error:
                errors.append(error)

    for repo, pages in linked_repositories().items():
        contexts_by_repo.setdefault(repo, []).extend(f"page:{page}" for page in pages)

    for repo, contexts in sorted(contexts_by_repo.items()):
        deduplicated = tuple(dict.fromkeys(contexts))
        error = check_repository_public(repo, deduplicated)
        if error:
            errors.append(error)

    for repo, pages in linked_gitlab_repositories().items():
        error = check_gitlab_repository_public(
            repo,
            tuple(f"page:{page}" for page in pages),
        )
        if error:
            errors.append(error)

    for repo, ref, path, labels in manifest_deep_links(manifest):
        error = check_deep_link(repo, ref, path, labels)
        if error:
            errors.append(error)

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print(
        "All referenced GitHub/GitLab repositories, manifest PyPI packages, "
        "and deep links resolve publicly."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
