# GitHub Duplicate Issue Finder

Help maintainers find older reports that may describe the same problem as a new GitHub issue. The first release will compare BM25 keyword search, sentence embeddings, and a hybrid ranker against a held-out set of confirmed duplicates.

## Current status

The CLI can prepare an offline issue snapshot and rank issues with BM25 keyword search.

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

Run the same checks as CI before opening a PR.

```shell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow and [the evaluation design](docs/evaluation.md) for the planned comparison.
