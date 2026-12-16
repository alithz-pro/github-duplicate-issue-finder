# GitHub Duplicate Issue Finder

Help maintainers find older reports that may describe the same problem as a new GitHub issue. The first release will compare BM25 keyword search, sentence embeddings, and a hybrid ranker against a held-out set of confirmed duplicates.

## Current status

The foundation provides an installable CLI, automated checks, and a contributor workflow. The first search implementation starts with BM25 and an offline issue snapshot.

## Getting started

Install Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root.

```shell
uv sync --locked
uv run --locked duplicate-issues --help
```

Run the same checks as CI before opening a PR.

```shell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow and [the evaluation design](docs/evaluation.md) for the planned comparison.
