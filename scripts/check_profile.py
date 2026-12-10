"""Run the complete offline profile checks used locally and in CI.

Uses the current Python interpreter, requires no tokens or network access, and
never regenerates portfolio files. Stops at the first failing check.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = (
    ("scripts/validate_portfolio_schema.py",),
    ("scripts/profile_maintenance.py", "check"),
    ("scripts/sync_readme_snapshot.py", "check"),
    ("scripts/sync_projects_index.py", "check"),
    ("scripts/sync_statistics.py", "check"),
    ("scripts/refresh_repository_inventory.py", "check"),
    ("scripts/generate_portfolio_overview.py", "--check"),
    ("scripts/generate_topic_statistics.py", "--check"),
    ("scripts/generate_evidence_radar.py", "--check"),
    ("scripts/validate_generated_svgs.py",),
    ("-m", "unittest", "discover", "-s", "tests", "-v"),
)


def check_syntax(root: Path) -> bool:
    """Compile scripts/tests in memory, without executing code or writing bytecode."""
    for folder in ("scripts", "tests"):
        for path in sorted((root / folder).rglob("*.py")):
            try:
                compile(path.read_bytes(), str(path), "exec")
            except SyntaxError as exc:
                print(f"ERROR: {path.relative_to(root)}:{exc.lineno}: {exc.msg}", flush=True)
                return False
            except OSError as exc:
                print(f"ERROR: Cannot read {path.relative_to(root)}: {exc}", flush=True)
                return False
    return True


def run_checks(root: Path = ROOT, checks: tuple[tuple[str, ...], ...] = CHECKS) -> int:
    """Run each check from the repository root and preserve a failing exit status."""
    print("Checking Python syntax...", flush=True)
    if not check_syntax(root):
        return 1
    for arguments in checks:
        label = " ".join(arguments)
        print(f"\nChecking: {label}", flush=True)
        result = subprocess.run([sys.executable, "-B", *arguments], cwd=root, check=False)
        if result.returncode:
            print(f"ERROR: Check failed: {label} (exit {result.returncode})", flush=True)
            return result.returncode if result.returncode > 0 else 1
    print("\nAll offline profile checks passed.", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    return run_checks()


if __name__ == "__main__":
    raise SystemExit(main())
