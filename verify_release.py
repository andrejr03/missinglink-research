"""Compare this copy with RELEASE_MANIFEST.json. Standard library only.

    python3 verify_release.py

Reports files that are missing, changed or not listed. It shows that a copy is intact, not that a result is right."""

from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "RELEASE_MANIFEST.json"
IGNORED = {".git", ".venv", "__pycache__", ".pytest_cache", "work"}


def present():
    for path in ROOT.rglob("*"):
        parts = path.relative_to(ROOT).parts
        if path.is_file() and not IGNORED & set(parts) and path not in (MANIFEST,) and path.name != ".DS_Store":
            yield "/".join(parts)


def main():
    listed = {f["path"]: f["sha256"] for f in json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]}
    found = set(present())
    problems = [f"missing: {p}" for p in sorted(set(listed) - found)] + [f"not listed: {p}" for p in sorted(found - set(listed))]
    problems += [f"changed: {p}" for p in sorted(found & set(listed)) if sha256((ROOT / p).read_bytes()).hexdigest() != listed[p]]
    print("\n".join(problems) if problems else f"PASS: {len(listed)} files match the release manifest")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
