"""The starter-file check in submission/conftest.py: which files count as missing."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("starter_check", Path(__file__).resolve().parents[1] / "conftest.py")
assert SPEC is not None and SPEC.loader is not None
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


def test_all_missing_in_empty_dir(tmp_path: Path) -> None:
    assert CHECK.missing_starter_files(tmp_path) == list(CHECK.REQUIRED)


def test_none_missing_when_all_present(tmp_path: Path) -> None:
    for rel in CHECK.REQUIRED:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("x", encoding="utf-8")
    assert CHECK.missing_starter_files(tmp_path) == []


def test_directory_does_not_count_as_file(tmp_path: Path) -> None:
    (tmp_path / "fertility.py").mkdir()
    assert "fertility.py" in CHECK.missing_starter_files(tmp_path)


def test_real_starter_kit_is_complete() -> None:
    assert CHECK.missing_starter_files(CHECK.STARTER_KIT) == []
