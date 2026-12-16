# Fixture demo

The terminal replay shows the synthetic snapshot import, BM25 keyword search, and CPU semantic search on a paraphrased query. Follow the [quick start](../README.md#quick-start) to run the same commands from a fresh checkout.

![Terminal replay showing the fixture import and the known original ranking first with BM25 and CPU semantic search](fixture-demo.gif)

## Terminal output

The replay uses Windows paths and a locally cached copy of the pinned encoder. The committed fixture and its issue links are synthetic.

### Import the synthetic snapshot

```text
Imported 4 issues and 1 judgments to data\demo-snapshot
```

### Find the earlier report with BM25

```text
1. #12 Preview goes blank when switching editor tabs (BM25 3.908)
   https://example.invalid/acme/draftpad/issues/12
   Open a Markdown preview, switch tabs, then return. The preview is blank.
2. #18 Preview uses the incorrect font (BM25 0.553)
   https://example.invalid/acme/draftpad/issues/18
   The rendered Markdown uses the default font even when a font is configured.
```

### Search a paraphrase with CPU embeddings

```text
1. #12 Preview goes blank when switching editor tabs (cosine 0.809)
   https://example.invalid/acme/draftpad/issues/12
   Open a Markdown preview, switch tabs, then return. The preview is blank.
2. #18 Preview uses the incorrect font (cosine 0.689)
   https://example.invalid/acme/draftpad/issues/18
   The rendered Markdown uses the default font even when a font is configured.
```

Issue `#24` was filed at the cutoff and issue `#30` was filed later. Both searches exclude them. This fixture verifies the CLI behavior. The [separate VS Code benchmark](hybrid-benchmark.md) compares retrieval quality on held-out queries.
