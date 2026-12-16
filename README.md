# GitHub Duplicate Issue Finder

Help maintainers find older reports that may describe the same problem as a new GitHub issue. The first release will compare BM25 keyword search, sentence embeddings, and a hybrid ranker against a held-out set of confirmed duplicates.

## Current status

The CLI can prepare an offline issue snapshot. The first search implementation will use that snapshot to rank issues with BM25.

## Getting started

Install Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root.

```shell
uv sync --locked
uv run --locked duplicate-issues --help
```

Run the importer on the synthetic fixture before trying the real corpus.

```shell
uv run --locked duplicate-issues import-snapshot --fixture tests/fixtures/issues.json --output data/demo-snapshot
```

The output contains separate issue, judgment, and manifest files. See [the snapshot guide](docs/snapshot.md) for the GitBugs import and the fields each output contains.

Run the same checks as CI before opening a PR.

```shell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow and [the evaluation design](docs/evaluation.md) for the planned comparison.
