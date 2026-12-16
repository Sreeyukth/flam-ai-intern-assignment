"""Tests for run_logged.py: results directories are never overwritten and runs are recorded."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import run_logged  # noqa: E402


def test_refuses_existing_results_dir(tmp_path: Path) -> None:
    run_logged.make_results_dir(tmp_path, "X-EXP-001")
    with pytest.raises(FileExistsError):
        run_logged.make_results_dir(tmp_path, "X-EXP-001")


def test_records_command_output_and_input_hash(tmp_path: Path) -> None:
    inp = tmp_path / "in.txt"
    inp.write_text("abc", encoding="utf-8")
    rc = run_logged.main(["--exp-id", "X-EXP-002", "--out-root", str(tmp_path),
                          "--input", str(inp), "--", sys.executable, "-c", "print('hi')"])
    out = tmp_path / "X-EXP-002"
    record = json.loads((out / "run.json").read_text(encoding="utf-8"))
    assert rc == 0
    assert (out / "stdout.txt").read_text(encoding="utf-8") == "hi\n"
    # sha256("abc") is a published test vector
    assert record["inputs_sha256"][str(inp)] == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    assert record["returncode"] == 0


def test_unlaunchable_command_still_leaves_run_json(tmp_path: Path) -> None:
    # Regression for A2-EXP-002a: a command that cannot start must not leave an empty results dir.
    rc = run_logged.main(["--exp-id", "X-EXP-003", "--out-root", str(tmp_path),
                          "--", "definitely-not-a-real-program-xyz"])
    record = json.loads((tmp_path / "X-EXP-003" / "run.json").read_text(encoding="utf-8"))
    assert rc == 127
    assert record["launch_error"].startswith("FileNotFoundError")


def test_redacts_home_directory(tmp_path: Path, monkeypatch) -> None:
    fake_home = str(tmp_path / "home" / "someuser")
    monkeypatch.setattr(run_logged, "HOME", fake_home)
    rc = run_logged.main(["--exp-id", "X-EXP-004", "--out-root", str(tmp_path), "--",
                          sys.executable, "-c", f"import sys; print({fake_home!r}); sys.stderr.write({fake_home!r})"])
    out = tmp_path / "X-EXP-004"
    assert rc == 0
    assert (out / "stdout.txt").read_text(encoding="utf-8") == "~\n"
    assert (out / "stderr.txt").read_text(encoding="utf-8") == "~"
    record = (out / "run.json").read_text(encoding="utf-8")
    assert fake_home not in record and "redaction" in record
