from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path

import pytest

from duplicate_issue_finder.__main__ import main

np = pytest.importorskip("numpy")
semantic = import_module("duplicate_issue_finder.semantic")


@pytest.fixture
def search_data(tmp_path, monkeypatch):
    snapshot = tmp_path / "snapshot"
    fixture = Path(__file__).parent / "fixtures" / "issues.json"
    main(["import-snapshot", "--fixture", str(fixture), "--output", str(snapshot)])
    batches = []

    def encode(self, texts):
        batches.append(texts)
        for text in texts:
            vector = np.zeros(384, dtype=np.float32)
            vector[1 if "incorrect font" in text else 0] = 4
            yield vector

    monkeypatch.setattr(semantic.CpuEncoder, "__call__", encode)
    return snapshot, tmp_path / "cache", batches


def test_semantic_cli_filters_candidates_and_reuses_vectors(search_data, capsys):
    snapshot, cache, batches = search_data
    capsys.readouterr()
    command = [
        "search",
        "--snapshot",
        str(snapshot),
        "--title",
        "Markup panel disappears",
        "--ranker",
        "semantic",
        "--cache-dir",
        str(cache),
        "--offline",
        "--before",
        "2024-01-08T11:00:00Z",
    ]
    assert main(command) == 0
    output = capsys.readouterr().out
    assert (
        "1. #12 Preview goes blank when switching editor tabs (cosine 1.000)" in output
    )
    assert "2. #18 Preview uses the incorrect font (cosine 0.000)" in output
    assert "#24" not in output and "#30" not in output
    assert [len(batch) for batch in batches] == [1, 4]
    assert "Open a Markdown preview" in batches[1][0]

    assert main([*command, "--exclude-issue", "12"]) == 0
    assert "1. #18" in capsys.readouterr().out
    assert [len(batch) for batch in batches] == [1, 4, 1]


def test_cache_changes_with_model_and_snapshot_and_recovers_from_damage(
    search_data, monkeypatch
):
    snapshot, cache, batches = search_data
    path = snapshot / "issues.json"
    first = semantic.SemanticIndex(path, cache)
    first.rank("markup", before=datetime(2024, 2, 1, tzinfo=UTC))
    first.path.write_bytes(b"corrupt")
    repaired = semantic.SemanticIndex(path, cache)
    assert repaired.vectors.shape == (4, 384)
    assert [len(batch) for batch in batches] == [1, 4, 4]

    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    second = semantic.SemanticIndex(path, cache)
    monkeypatch.setattr(semantic, "MODEL_REVISION", "a-different-model-revision")
    third = semantic.SemanticIndex(path, cache)
    assert second.path.parent == first.path.parent
    assert second.path.name != first.path.name
    assert third.path.parent != second.path.parent
    assert third.path.name == second.path.name
