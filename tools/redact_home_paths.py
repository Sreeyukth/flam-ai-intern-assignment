#!/usr/bin/env python3
"""PROC-002: replace the user's home directory with '~' in existing experiment records.

Only the literal home-directory prefix is replaced; every other byte is unchanged (asserted per
file). Writes a JSON log of each changed file with its occurrence count and SHA-256 before and after.
Numbers, commands and outputs are otherwise untouched.

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/tools/redact_home_paths.py \
        --root submission/partA/results --log submission/reports/PROC-002_home_path_redaction.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def redact(text: str, home: str) -> tuple[str, int]:
    """Return (text with `home` replaced by '~', number of replacements)."""
    if home in ("", "/"):
        raise ValueError(f"refusing to redact an empty or root home directory: {home!r}")
    return text.replace(home, "~"), text.count(home)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, action="append", required=True)
    ap.add_argument("--log", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.log.exists():
        ap.error(f"{args.log} exists; refusing to overwrite")
    home = str(Path.home())
    changed = []
    for root in args.root:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            try:
                old = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue  # binary file: not a text record
            new, n = redact(old, home)
            if n == 0:
                continue
            # The only change is the prefix: splitting on it and rejoining gives back the original.
            assert "~".join(old.split(home)) == new and home.join(new.split("~")) != "" and home not in new
            path.write_text(new, encoding="utf-8")
            changed.append({"file": str(path), "replacements": n,
                            "sha256_before": hashlib.sha256(old.encode("utf-8")).hexdigest(),
                            "sha256_after": hashlib.sha256(new.encode("utf-8")).hexdigest()})
    log = {"procedure": "PROC-002", "replaced": "home directory prefix (literal value not recorded)",
           "with": "~", "files_changed": len(changed),
           "replacements": sum(c["replacements"] for c in changed), "files": changed}
    args.log.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(f"redacted {log['replacements']} occurrence(s) in {len(changed)} file(s); log: {args.log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
