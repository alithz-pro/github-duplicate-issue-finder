"""Rank local issues with a revision-pinned CPU sentence encoder."""

from collections.abc import Iterable
from datetime import datetime
from functools import cached_property
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from numpy.typing import NDArray

from duplicate_issue_finder.search import Issue, parse_issues

MODEL = "BAAI/bge-small-en-v1.5"
MODEL_REPOSITORY = "Qdrant/bge-small-en-v1.5-onnx-Q"
MODEL_REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
DEFAULT_CACHE = Path("artifacts/semantic")
_DIMENSIONS = 384
_CACHE_VERSION = "v1"


class CpuEncoder:
    def __init__(self, cache_dir: Path, *, offline: bool) -> None:
        self.cache_dir = cache_dir
        self.offline = offline

    @cached_property
    def model(self):
        from fastembed import TextEmbedding
        from httpx import HTTPError
        from huggingface_hub import snapshot_download
        from huggingface_hub.errors import (
            IncompleteSnapshotError,
            LocalEntryNotFoundError,
        )

        try:
            path = snapshot_download(
                MODEL_REPOSITORY,
                revision=MODEL_REVISION,
                allow_patterns=["*.json", "vocab.txt", "model_optimized.onnx"],
                cache_dir=self.cache_dir,
                local_files_only=self.offline,
                token=False,
            )
        except (HTTPError, IncompleteSnapshotError, LocalEntryNotFoundError) as error:
            mode = "read the cached" if self.offline else "download the"
            raise OSError(f"could not {mode} pinned encoder: {error}") from error
        return TextEmbedding(
            model_name=MODEL,
            specific_model_path=path,
            providers=["CPUExecutionProvider"],
            threads=2,
        )

    def __call__(self, texts: list[str]) -> Iterable[NDArray[np.float32]]:
        # Dynamic quantization can depend on the other texts in an inference batch.
        return self.model.embed(texts, batch_size=1)


def _encode(encoder: CpuEncoder, texts: list[str]) -> NDArray[np.float32]:
    vectors = np.asarray(list(encoder(texts)), dtype=np.float32)
    if vectors.shape != (len(texts), _DIMENSIONS) or not np.isfinite(vectors).all():
        raise ValueError("encoder returned invalid vectors")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(norms == 0) or not np.isfinite(norms).all():
        raise ValueError("encoder returned vectors with invalid norms")
    return vectors / norms


class SemanticIndex:
    def __init__(self, snapshot: Path, cache_dir: Path, *, offline: bool = False):
        content = snapshot.read_bytes()
        self.issues = parse_issues(content.decode("utf-8"))
        digest = sha256(content).hexdigest()
        self.path = (
            cache_dir / "vectors" / _CACHE_VERSION / MODEL_REVISION / f"{digest}.npy"
        )
        self.encoder = CpuEncoder(cache_dir / "models", offline=offline)

    @cached_property
    def vectors(self) -> NDArray[np.float32]:
        try:
            cached = np.load(self.path, allow_pickle=False)
        except (FileNotFoundError, EOFError, ValueError):
            cached = None
        if isinstance(cached, np.lib.npyio.NpzFile):
            cached.close()
        if (
            isinstance(cached, np.ndarray)
            and cached.shape == (len(self.issues), _DIMENSIONS)
            and cached.dtype == np.float32
            and np.allclose(np.linalg.norm(cached, axis=1), 1.0, atol=1e-5)
        ):
            return cached

        vectors = _encode(
            self.encoder, [f"{issue.title}\n{issue.body}" for issue in self.issues]
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            dir=self.path.parent, suffix=".tmp", delete=False
        ) as file:
            temporary = Path(file.name)
        try:
            with temporary.open("wb") as file:
                np.save(file, vectors, allow_pickle=False)
            temporary.replace(self.path)
        finally:
            temporary.unlink(missing_ok=True)
        return vectors

    def rank(
        self,
        query: str,
        *,
        before: datetime,
        exclude_issue: int | None = None,
        limit: int = 5,
    ) -> list[tuple[Issue, float]]:
        if not query.strip():
            raise ValueError("query must contain issue text")
        eligible = [
            row
            for row, issue in enumerate(self.issues)
            if issue.created_at < before and issue.number != exclude_issue
        ]
        if not eligible:
            return []
        query_vector = _encode(self.encoder, [query])[0]
        scores = np.clip(self.vectors[eligible] @ query_vector, -1.0, 1.0)
        results = [
            (self.issues[row], float(score))
            for row, score in zip(eligible, scores, strict=True)
        ]
        return sorted(results, key=lambda result: (-result[1], result[0].number))[
            :limit
        ]
