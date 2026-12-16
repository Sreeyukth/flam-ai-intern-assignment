#!/usr/bin/env python3
"""Run one experiment command and record it reproducibly.

Creates a fresh results directory `<out-root>/<exp-id>/` (refuses if it exists), runs the command
from the current working directory, and saves:
  stdout.txt, stderr.txt  -- raw output of the command
  run.json                -- command, cwd, UTC start, duration, exit code, Python/OS, package
                             versions, SHA-256 of declared inputs and of files under --hash-dir

Usage (from the starter_kit/ root):
    submission/.venv/bin/python submission/tools/run_logged.py \
        --exp-id A2-EXP-001 --out-root submission/partA/results \
        --input fertility.py --input corpus_sample/eng_sample.txt \
        -- submission/.venv/bin/python fertility.py --tokenizer gpt2 ...
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import logging
import os
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger("run_logged")

TRACKED_PACKAGES = ("numpy", "tiktoken", "transformers", "tokenizers", "sentencepiece", "regex",
                    "huggingface_hub", "pytest")
TRACKED_ENV = ("TIKTOKEN_CACHE_DIR", "HF_HOME", "PYTHONHASHSEED")


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 of a file's bytes."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


HOME = str(Path.home())


def redact_home(text: str) -> str:
    """Replace the user's home directory with '~' so records carry no local username."""
    return text.replace(HOME, "~") if HOME not in ("", "/") else text


def package_versions(names: tuple[str, ...]) -> dict[str, str | None]:
    """Installed version of each package in the harness's interpreter, or None if absent."""
    out: dict[str, str | None] = {}
    for name in names:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = None
    return out


def make_results_dir(out_root: Path, exp_id: str) -> Path:
    """Create `<out_root>/<exp_id>`; raise FileExistsError if it already exists (never overwrite)."""
    target = out_root / exp_id
    if target.exists():
        raise FileExistsError(f"{target} already exists; use a new experiment ID or a -rN suffix")
    target.mkdir(parents=True)
    return target


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    ap = argparse.ArgumentParser(description="Run a command and record it under a results dir.")
    ap.add_argument("--exp-id", required=True)
    ap.add_argument("--out-root", required=True, type=Path)
    ap.add_argument("--input", action="append", default=[], type=Path,
                    help="input file to checksum (repeatable)")
    ap.add_argument("--hash-dir", action="append", default=[], type=Path,
                    help="directory whose files are checksummed, e.g. a tokenizer cache")
    ap.add_argument("--note", default="", help="free-text purpose of the run")
    ap.add_argument("command", nargs=argparse.REMAINDER, help="command after `--`")
    args = ap.parse_args(argv)

    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        ap.error("no command given after --")
    missing = [str(p) for p in args.input if not p.is_file()]
    if missing:
        ap.error(f"input file(s) not found: {missing}")

    results = make_results_dir(args.out_root, args.exp_id)
    started = dt.datetime.now(dt.timezone.utc)
    t0 = time.perf_counter()
    launch_error: str | None = None
    try:
        proc = subprocess.run(command, capture_output=True, text=True)
        stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
    except OSError as exc:  # command could not start; still leave a record behind
        launch_error = f"{type(exc).__name__}: {exc}"
        stdout, stderr, returncode = "", launch_error + "\n", 127
    duration = time.perf_counter() - t0

    (results / "stdout.txt").write_text(redact_home(stdout), encoding="utf-8")
    (results / "stderr.txt").write_text(redact_home(stderr), encoding="utf-8")
    hashed_dirs = {
        str(d): {str(p.relative_to(d)): sha256_file(p) for p in sorted(d.rglob("*")) if p.is_file()}
        for d in args.hash_dir if d.is_dir()
    }
    record = {
        "exp_id": args.exp_id,
        "note": args.note,
        "command": shlex.join(command),
        "cwd": os.getcwd(),
        "started_utc": started.isoformat(timespec="seconds"),
        "duration_s": round(duration, 3),
        "returncode": returncode,
        "launch_error": launch_error,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": package_versions(TRACKED_PACKAGES),
        "env": {k: os.environ.get(k) for k in TRACKED_ENV},
        "inputs_sha256": {str(p): sha256_file(p) for p in args.input},
        "hashed_dirs": hashed_dirs,
    }
    record["redaction"] = "home directory replaced by '~' in run.json, stdout.txt and stderr.txt"
    (results / "run.json").write_text(
        redact_home(json.dumps(record, indent=2, ensure_ascii=False)) + "\n", encoding="utf-8")
    sys.stdout.write(stdout)
    sys.stderr.write(stderr)
    log.info("exit=%d duration=%.2fs -> %s", returncode, duration, results)
    return returncode


if __name__ == "__main__":
    sys.exit(main())
