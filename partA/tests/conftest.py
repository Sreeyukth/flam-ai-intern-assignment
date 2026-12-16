"""Shared fixtures for Part A tests: repo paths, module loading, and the gpt2 tokenizer if cached."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parents[3]  # starter_kit/
TIKTOKEN_CACHE = REPO / "submission" / ".cache" / "tiktoken"


def load(path: Path, name: str) -> ModuleType:
    """Import a script file as a module (its `__main__` block does not run)."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, path
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def original() -> ModuleType:
    return load(REPO / "fertility.py", "fertility_original")


@pytest.fixture(scope="session")
def variant_h1() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-002/fertility_h1.py", "fertility_h1")


@pytest.fixture(scope="session")
def variant_h2() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-003/fertility_h2.py", "fertility_h2")


@pytest.fixture(scope="session")
def variant_h3() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-004/fertility_h3.py", "fertility_h3")


@pytest.fixture(scope="session")
def gpt2_encode():
    """tiktoken gpt2 `encode`, from the project cache only; skip if the cache is absent."""
    if not TIKTOKEN_CACHE.is_dir() or not any(TIKTOKEN_CACHE.iterdir()):
        pytest.skip("gpt2 BPE files not cached in submission/.cache/tiktoken")
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(TIKTOKEN_CACHE))
    tiktoken = pytest.importorskip("tiktoken")
    return tiktoken.get_encoding("gpt2").encode


@pytest.fixture(scope="session")
def corpus(original):
    """The starter samples, read with the original script's own `read_lines`."""
    return {lang: original.read_lines(str(REPO / f"corpus_sample/{lang}_sample.txt"))
            for lang in ("eng", "hin")}


@pytest.fixture(scope="session")
def variant_f1() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-005/fertility_f1.py", "fertility_f1")


@pytest.fixture(scope="session")
def variant_f2() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-006/fertility_f2.py", "fertility_f2")


@pytest.fixture(scope="session")
def variant_f4a() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-008/fertility_f4a_nostrip.py", "fertility_f4a")


@pytest.fixture(scope="session")
def variant_f4b() -> ModuleType:
    return load(REPO / "submission/partA/experiments/A2-EXP-008/fertility_f4b_noskip.py", "fertility_f4b")
