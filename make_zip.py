"""Package the project into marketing-agent.zip (excluding secrets and caches)."""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "marketing-agent.zip"

EXCLUDE_DIRS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
                ".mypy_cache", ".ruff_cache", "dist", "build", ".idea", ".vscode"}
EXCLUDE_FILES = {".env", "marketing-agent.zip"}


def should_include(path: Path) -> bool:
    if any(part in EXCLUDE_DIRS for part in path.parts):
        return False
    if path.name in EXCLUDE_FILES:
        return False
    return path.suffix not in {".pyc", ".pyo", ".log"}


def main() -> None:
    count = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("*")):
            if path.is_file() and should_include(path.relative_to(ROOT)):
                zf.write(path, Path("marketing-agent") / path.relative_to(ROOT))
                count += 1
    print(f"Wrote {OUT} ({count} files)")


if __name__ == "__main__":
    main()
