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

## Held-out results

All six queries had one known target and between 23,091 and 31,287 eligible issues. Two offline runs reproduced the candidate counts, rankings, and quality metrics with the same cache. Latency is the median of one ranker call per query from the first run on Windows with an Intel Core i7-13650HX and Python 3.13. The model was loaded, the vectors were in memory, and the hybrid timing includes both baseline calls and fusion. The measurement excludes snapshot loading, the benchmark's eligibility checks, and cache preparation. Loading and warming the cached encoder and vectors took about 2.6 seconds in this run. Building the disk cache in a separate pass took about 22 minutes with eight parallel CPU sessions. Those sessions matched the standard encoder exactly on a 165-issue sample.

| Ranker | Hit@1 | Recall@5 | MRR | Median warm latency |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 2/6 | 2/6 | 0.333440 | 1,505.3 ms |
| Semantic | 2/6 | 2/6 | 0.353903 | 128.6 ms |
| Hybrid (RRF) | 2/6 | 2/6 | 0.349937 | 1,628.9 ms |

| Query → known original | Eligible | BM25 rank | Semantic rank | Hybrid rank |
| --- | ---: | ---: | ---: | ---: |
| [#139067](https://github.com/microsoft/vscode/issues/139067) → #137367 | 23,091 | 3,957 | 1 | 13 |
| [#159605](https://github.com/microsoft/vscode/issues/159605) → #149033 | 25,990 | 9,409 | 734 | 1,565 |
| [#164773](https://github.com/microsoft/vscode/issues/164773) → #148034 | 26,624 | 4,085 | 625 | 1,273 |
| [#180659](https://github.com/microsoft/vscode/issues/180659) → #180222 | 28,502 | 1 | 107 | 1 |
| [#195498](https://github.com/microsoft/vscode/issues/195498) → #191447 | 30,362 | 28,281 | 9 | 47 |
| [#203218](https://github.com/microsoft/vscode/issues/203218) → #203114 | 31,287 | 1 | 1 | 1 |

The bracket-guide query [#139067](https://github.com/microsoft/vscode/issues/139067) shows a fusion failure. Semantic search put the confirmed original first, while BM25 put it at rank 3,957. The hybrid moved it to rank 13 and put another bracket-guide report first. For the async tokenization query [#180659](https://github.com/microsoft/vscode/issues/180659), BM25 put the known original first and fusion preserved that rank even though semantic search put it at 107. All three struggled with the FIFO deletion query [#164773](https://github.com/microsoft/vscode/issues/164773). The known original describes the issue using *named pipe* and *mkfifo*, and the best rank was 625. Other retrieved reports have no judgments in this pilot.

The semantic ranker had the highest MRR and lowest warm median latency on this machine. All three tied on top-five recall, and the semantic and BM25 hits covered different cases. With six queries from one repository, the comparison gives too little evidence to change the CLI default. BM25 remains the default and semantic search is available on request. The warm timings represent these implementations, including BM25's per-query corpus pass.

## Learning exercise

Compute the original issue's RRF score for query #139067 from ranks 1 and 3,957. Compare it with a candidate ranked 20th by both baselines to see how agreement can outweigh a strong result from one ranker.
