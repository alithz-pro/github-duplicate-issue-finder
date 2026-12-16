# Evaluation design

## Research question

How often do BM25, sentence embeddings, and a combination of their rankings surface the known original issue in the first five results?

## Planned protocol

- Use a versioned offline snapshot and keep duplicate judgments separate from ranking inputs. Record source repositories, coverage, label checks, and exclusions in the data manifest.
- Search only issues in the same repository that were filed earlier than the query. Leave out the query itself and exclude cases where the known original was filed later. Omit duplicate-marking comments, labels, and explicit duplicate references from ranking inputs. Document the possible influence of later edits to snapshot text.
- Freeze evaluation queries and candidate eligibility before tuning. Keep queries from a known duplicate group in the same split. Compare all rankers on the same held-out queries and candidate sets.
- Report Hit@1, Recall@5, mean reciprocal rank, and latency under stated cache conditions. Include query counts and examples of lexical matches, paraphrases, and similar symptoms with different causes. Treat unlinked candidates as unjudged when interpreting errors.

## Toy exercise

Suppose the known original is the third result. For that query, Hit@1 is 0, Recall@5 is 1, and reciprocal rank is 1/3. Predict what happens to all three scores when the original moves to position 6. Use that example when you review the first metric tests.

## Frozen VS Code pilot

Rebuild the snapshot with the pinned sources and command in the [snapshot guide](snapshot.md). The [protocol](../benchmarks/vscode-v1.json) records the SHA-256 of `issues.json` and the confirmed queries. The evaluator refuses a corpus with a different checksum. Every query uses its archived title and body, with candidates restricted to the same snapshot and a strictly earlier creation time. The query itself is excluded.

The protocol started with 255 eligible queries from the provisional link table. It grouped connected issues before sampling, using the lowest issue number in each connected group as its identifier. It set aside the seven queries in groups touched by the [prior spot check](data.md#label-spot-check). The first 48 remaining queries ordered by the SHA-256 of `vscode-v1:sample:<query>` were checked for explicit duplicate declarations. The check inspected the first 100 source comments per query and required a GitHub `MEMBER`, `OWNER`, or `COLLABORATOR` as the author. The remaining 200 queries were unsampled. Of the 48, 38 had no qualifying comment for a provisional target, and one had a direct cross-reference in the archived text. The nine remaining groups were ordered by the SHA-256 of `vscode-v1:split:<group>`. The first third went to development and the rest to the held-out test split.

Each protocol row stores `[query, group, split, {target: comment_id}]`. Verify a judgment at `https://github.com/microsoft/vscode/issues/<query>#issuecomment-<comment_id>`. For example, [the comment on issue #148600](https://github.com/microsoft/vscode/issues/148600#issuecomment-1115529587) identifies issue #148447. The first release comparison should use the six held-out queries after the rankers are frozen. The sample is small, restricted to one repository, and biased toward cases with explicit maintainer comments. Unlinked candidates are unjudged, and the snapshot may include edits made after issue creation.

```shell
uv run --locked python -m duplicate_issue_finder.benchmark --snapshot data/vscode-snapshot --protocol benchmarks/vscode-v1.json --split dev
```

The JSON report includes selection counts, eligible candidates per query, the top five, and three macro-averaged metrics. **Hit@1** checks whether rank one is a known target. **Recall@5** divides the number of known targets found in the first five by the total known targets for that query. **Mean reciprocal rank (MRR)** averages the inverse rank of the first known target across the returned ranking, using zero for a miss.

BM25 found none of the three development duplicates in its first five results. Development Hit@1 and Recall@5 were both `0/3`, and MRR was `0.000981`. The held-out split is reserved for the ranker comparison.
