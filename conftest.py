"""Stop a test run at once, with one clear message, when the starter-kit files are not beside this folder.

The tests read the provided starter files (fertility.py, corpus_sample/, bench/) from the folder above this one,
so this folder must sit at starter_kit/submission/. Without them, about 60 tests fail with unhelpful errors.
"""

from __future__ import annotations

from pathlib import Path

import pytest

STARTER_KIT = Path(__file__).resolve().parent.parent
REQUIRED = (
    "fertility.py",
    "corpus_sample/eng_sample.txt",
    "corpus_sample/hin_sample.txt",
    "bench/model_spec.md",
    "bench/bench_log.csv",
)


def missing_starter_files(root: Path) -> list[str]:
    """Paths in REQUIRED, relative to root, that are not existing files (empty list when all are present)."""
    return [rel for rel in REQUIRED if not (root / rel).is_file()]


def pytest_configure(config: pytest.Config) -> None:
    """Exit before collection if any starter file is missing."""
    missing = missing_starter_files(STARTER_KIT)
    if missing:
        pytest.exit(
            f"starter-kit files not found in {STARTER_KIT}: {', '.join(missing)}. "
            "Place this folder at starter_kit/submission/, beside the provided fertility.py, corpus_sample/ "
            "and bench/, and run pytest from starter_kit/.",
            returncode=4,
        )
