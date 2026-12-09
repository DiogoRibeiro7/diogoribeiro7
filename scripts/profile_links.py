"""Offline discovery and file-target checks for the profile's Markdown pages."""

from __future__ import annotations

import html
import os
import re
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


def public_pages(root: Path) -> tuple[Path, ...]:
    """Include new top-level portfolio pages without maintaining a second list."""
    return tuple(sorted(path for path in root.glob("*.md") if path.is_file()))


def _mask(text: str) -> str:
    """Hide non-rendered content while preserving diagnostic line numbers."""
    return re.sub(r"[^\r\n]", " ", text)


def _visible_text(text: str) -> str:
    text = re.sub(r"<!--[\s\S]*?-->", lambda match: _mask(match[0]), text)
    lines: list[str] = []
    fence = ""
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence:
            lines.append(_mask(line))
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
            lines.append(_mask(line))
        else:
            lines.append(line)
    return re.sub(
        r"(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)",
        lambda match: _mask(match[0]),
        "".join(lines),
    )


def _destination(text: str, start: int) -> str:
    """Read an inline/reference destination, including escaped or nested parentheses."""
    if start < len(text) and text[start] == "<":
        end = text.find(">", start + 1)
        return text[start + 1:end] if end >= 0 else ""
    depth = 0
    result: list[str] = []
    index = start
    while index < len(text):
        character = text[index]
        if character == "\\" and index + 1 < len(text):
            result.append(text[index + 1])
            index += 2
            continue
        if character.isspace() or (character == ")" and depth == 0):
            break
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        result.append(character)
        index += 1
    return "".join(result)


class _HTMLReferences(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.references: list[tuple[int, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in {"href", "src"} and value:
                self.references.append((self.getpos()[0], value))


def references(text: str) -> list[tuple[int, str]]:
    """Extract inline links/images, reference definitions, and HTML href/src values."""
    visible = _visible_text(text)
    parser = _HTMLReferences()
    parser.feed(visible)
    result = parser.references
    for match in re.finditer(r"(?<!\\)\]\(\s*|^ {0,3}\[[^\]\n]+\]:[ \t]*", visible, re.MULTILINE):
        target = _destination(visible, match.end())
        if target:
            result.append((visible.count("\n", 0, match.start()) + 1, html.unescape(target)))
    return sorted(set(result))


def check_local_links(root: Path) -> list[str]:
    """Check local file/image targets on every root page, without HTTP requests.

    Same-repository GitHub main-branch links resolve against the proposed tree.
    Fragments and remote resources are left to their respective renderers/audits.
    """
    root = root.absolute()
    errors: list[str] = []

    @lru_cache(maxsize=None)
    def directory_names(path: Path) -> set[str]:
        return {entry.name for entry in path.iterdir()}

    for page in public_pages(root):
        for line, target in references(page.read_text(encoding="utf-8")):
            context = f"{page.name}:{line}: {target}"
            try:
                url = urlsplit(target)
            except ValueError:
                errors.append(f"invalid link: {context}")
                continue
            base = page.parent
            path = unquote(url.path)
            if url.scheme or url.netloc:
                parts = path.split("/")
                if (url.scheme in {"http", "https"} and url.netloc.lower() == "github.com"
                        and len(parts) >= 6
                        and "/".join(parts[1:3]).casefold() == "diogoribeiro7/diogoribeiro7"
                        and parts[3] in {"blob", "tree"} and parts[4] == "main"):
                    base = root
                    path = "/".join(parts[5:])
                else:
                    continue
            if not path:
                continue
            destination = Path(os.path.abspath(base / path))
            if not destination.is_relative_to(root) or not destination.resolve().is_relative_to(root.resolve()):
                errors.append(f"local link leaves repository: {context}")
                continue
            # Compare names explicitly so Windows also detects links that fail on GitHub.
            current = root
            for part in destination.relative_to(root).parts:
                if not current.is_dir() or part not in directory_names(current):
                    errors.append(f"missing local target (check filename case): {context}")
                    break
                current /= part
    return errors
