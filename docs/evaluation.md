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
