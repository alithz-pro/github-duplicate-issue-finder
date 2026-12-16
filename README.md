# GitHub Duplicate Issue Finder

Help maintainers find older reports that may describe the same problem as a new GitHub issue. The first release will compare BM25 keyword search, sentence embeddings, and a hybrid ranker against a held-out set of confirmed duplicates.

## Current status

The CLI can prepare an offline issue snapshot and rank earlier issues with BM25 or a CPU sentence encoder.

## Getting started

Install Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root.

```shell
uv sync --locked
uv run --locked duplicate-issues --help
```

Run the importer on the synthetic fixture before trying the real corpus.

```shell
uv run --locked duplicate-issues import-snapshot --fixture tests/fixtures/issues.json --output data/demo-snapshot
uv run --locked duplicate-issues search --snapshot data/demo-snapshot --title "Markdown preview goes blank when switching tabs" --before 2024-01-08T11:00:00Z
```

The example ranks issue `#12` first. The search returns up to five earlier reports with titles, links, and excerpts. `--before` replays a historical query, and `--exclude-issue` can remove a specific report from consideration. Omit `--before` to search as of the current time.

BM25 gives more weight to terms that appear in fewer eligible reports and accounts for differences in report length. Search reads `issues.json` only, and later reports never contribute to the scores of older reports. See [the snapshot guide](docs/snapshot.md) for the GitBugs import and the output fields.

## Semantic search

After importing the fixture, run the CPU ranker with its optional dependencies.

```shell
uv run --locked --with-requirements requirements-semantic.txt duplicate-issues search --ranker semantic --snapshot data/demo-snapshot --title "Markup panel clears when returning to an editor tab" --before 2024-01-08T11:00:00Z
```

The first run downloads a [pinned quantized BGE-small ONNX export](https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-Q/tree/aa8f8b060edb00e03bfdd08813a2949946c8ba55), about 66 MB. The encoder reads the title and body locally and returns a normalized 384-dimensional vector. The ranker computes cosine similarity as the dot product between these vectors, using issue number to break ties. It excludes issues at or after `--before` and honors `--exclude-issue`.

The default cache is `artifacts/semantic`. Use `--cache-dir` to choose another location. The index stores one vector per snapshot row and keys the cache by the model revision, vector format version, and SHA-256 of `issues.json`. With the model already cached, add `--offline` to use only local model files. Add `--offline` before `duplicate-issues` as well if uv should use only locally cached Python packages.

On the synthetic fixture, the paraphrased query ranks issue `#12` first at approximately `0.809`, ahead of the unrelated font issue at `0.689`. Try a query that shares more words with a different symptom and see whether the order changes. A cosine score measures closeness in the model's vector space and has no direct interpretation as a probability of duplication.

Run the same checks as CI before opening a PR.

```shell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked --with-requirements requirements-semantic.txt pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow and [the evaluation design](docs/evaluation.md) for the planned comparison.
