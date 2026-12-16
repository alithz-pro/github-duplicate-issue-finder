# GitHub Duplicate Issue Finder

Find older GitHub issues that may describe the same bug as a new report. The Python CLI searches a local snapshot with BM25 or a CPU sentence encoder. A separate benchmark compares both rankers with reciprocal rank fusion.

[Fixture demo](docs/fixture-demo.md) · [Quick start](#quick-start) · [Data provenance](docs/data.md) · [Benchmark results](docs/hybrid-benchmark.md#held-out-results) · [Known limitations](#known-limitations)

## Quick start

Install Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, import the synthetic fixture and search for an earlier report.

```shell
uv sync --locked
uv run --locked duplicate-issues import-snapshot --fixture tests/fixtures/issues.json --output data/demo-snapshot
uv run --locked duplicate-issues search --snapshot data/demo-snapshot --title "Markdown preview goes blank when switching tabs" --before 2024-01-08T11:00:00Z
```

The import creates four synthetic issues and one judgment. BM25 ranks issue `#12`, the known original, first. The search returns up to five earlier reports with titles, links, and excerpts. `--before` sets the cutoff and defaults to the current time. Use `--exclude-issue` to omit a specific issue during replay. Import requires a new output directory. For another import, choose a new path and pass it to `--snapshot`.

### Try CPU semantic search

Use the same snapshot with a paraphrased query.

```shell
uv run --locked --with-requirements requirements-semantic.txt duplicate-issues search --ranker semantic --snapshot data/demo-snapshot --title "Markup panel clears when returning to an editor tab" --before 2024-01-08T11:00:00Z
```

The first run downloads a [pinned BGE-small ONNX model](https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-Q/tree/aa8f8b060edb00e03bfdd08813a2949946c8ba55), about 66 MB. The encoder reads the title and body locally. It ranks the known original first at approximately `0.809` cosine similarity. The default cache is `artifacts/semantic`. Use `--cache-dir` to choose another location and add `--offline` after `search` to require cached model files.

## Benchmark results

The benchmark uses 32,828 VS Code issues from the GitBugs snapshot and six held-out queries with maintainer-confirmed duplicates. All three rankers achieved Recall@5 of **2/6**. Semantic search had the highest mean reciprocal rank and the lowest median warm latency on the benchmark machine.

| Ranker | Recall@5 | MRR | Median warm latency |
| --- | ---: | ---: | ---: |
| BM25 | 2/6 | 0.333440 | 1,505.3 ms |
| Semantic | 2/6 | 0.353903 | 128.6 ms |
| Hybrid (RRF) | 2/6 | 0.349937 | 1,628.9 ms |

The warm measurements exclude the one-time vector build. The [comparison report](docs/hybrid-benchmark.md) records the hardware and cache conditions, per-query ranks, failure cases, and the reproduction command. See the [corpus audit](docs/data.md) for sources and checksums, and the [snapshot guide](docs/snapshot.md) to prepare the real corpus.

## Known limitations

- The six held-out queries come from one repository. The pilot leaves unlinked results unjudged and the archived bodies may contain later edits.
- Cosine similarity measures closeness in the encoder's vector space. Its value has no direct interpretation as the probability of a duplicate.
- Building the semantic cache for the benchmark corpus took about 22 minutes on the measured machine using parallel CPU sessions. A cold run includes this work.

## Development

Run the same checks as CI before opening a PR.

```shell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked --with-requirements requirements-semantic.txt pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow and the [evaluation protocol](docs/evaluation.md) for the split and metrics.
