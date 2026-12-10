"""Write generated assets or verify them without changing the checkout."""

from __future__ import annotations

from pathlib import Path


def write_or_check(path: Path, expected: str, *, check: bool, command: str) -> int:
    """Return a failing status for missing/stale assets without repairing them."""
    if check:
        try:
            actual = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print(f"ERROR: Cannot read {path.name}: {exc}. Run: {command}")
            return 1
        if actual != expected:
            print(f"ERROR: {path.name} is stale. Run: {command}")
            return 1
        print(f"{path.name} matches its source data.")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(expected, encoding="utf-8")
    return 0
