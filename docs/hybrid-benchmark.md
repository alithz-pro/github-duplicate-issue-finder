# VS Code hybrid ranking benchmark

This comparison replays the [frozen VS Code protocol](../benchmarks/vscode-v1.json) on the same eligible issues for BM25, the pinned CPU encoder, and a hybrid ranker. See the [evaluation design](evaluation.md#frozen-vs-code-pilot) for the sampling, split, and labels.

## Rankers

BM25 ranks earlier issues with overlapping terms. BGE-small encodes titles and bodies and ranks all eligible issues by cosine similarity. The hybrid combines the full returned order from each ranker using [reciprocal rank fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf). Each issue receives `1 / (60 + rank)` per list it appears in, using one-based ranks. The issue number breaks ties. The fusion constant and model revision were fixed before scoring the held-out queries.

## Reproduce the comparison

Rebuild `data/vscode-snapshot` with the [snapshot guide](snapshot.md), then run the comparison from the repository root.

```shell
uv run --locked --with-requirements requirements-semantic.txt python -m duplicate_issue_finder.benchmark --compare --snapshot data/vscode-snapshot --protocol benchmarks/vscode-v1.json --split test
```

The first run encodes 32,828 issues and writes their vectors to disk. Later runs reuse the vector cache. Use `--split dev` for the three development cases. When the model files have been downloaded, append `--offline` to use local model files. The JSON report records each query's eligible count, known target rank, top five, metric values, and elapsed ranker time.
