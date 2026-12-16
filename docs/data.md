# Corpus audit

## Decision

Use the VS Code subset of GitBugs as the first offline retrieval corpus. It provides dated candidate issues plus an independent table of provisional duplicate links. Confirm the labels used for final evaluation against the original issue threads. Use IssueDupesLite later to test generalization across repositories.

## Sources and reuse

| Source | Snapshot | SHA-256 |
| --- | --- | --- |
| GitBugs issue text | [vscode_bugs.csv.zip](https://raw.githubusercontent.com/av9ash/gitbugs/eadf2d6794990a1aaa26d0ae15391f29f8969301/ms_vscode_bugs/vscode_bugs.csv.zip) | ccd1b74e20d198e4429433ca320ffcc5140465f59d80081100d263c9b9ca129b |
| GitBugs provisional links | [vscode_bugs-combined.csv](https://raw.githubusercontent.com/av9ash/gitbugs/eadf2d6794990a1aaa26d0ae15391f29f8969301/ms_vscode_bugs/vscode_bugs-combined.csv) | 6d2dcf1d0c153495675aa5ff6d999394164280f8de1db38d9b9d27f2c73e51a5 |
| IssueDupesLite | [CSV at pinned revision](https://huggingface.co/datasets/primordic/IssueDupesLite/resolve/902b5805afa93e8cb018bd3c860c0f3eba55029e/Primordic_IssueDupesLite.csv) | 7c8f5a30011ebf45b348d0d8028e724e59cbdd525d27ee669456c844fa63bba4 |

[GitBugs](https://github.com/av9ash/gitbugs) is published under CC BY 4.0. Cite [Patil, Tao, and Jadon](https://arxiv.org/abs/2504.09651) when using it. [IssueDupesLite](https://huggingface.co/datasets/primordic/IssueDupesLite) declares CC BY-SA 4.0 and supplies ten pairs per repository. Its pinned CSV contains 10,000 rows from 1,000 repositories, with no VS Code rows. The GitBugs snapshot makes a larger single-repository comparison possible. Keep upstream report text and mappings out of Git. The committed fixture is synthetic.

## Observed coverage

The issue ZIP contains 32,829 rows, representing 32,828 distinct issue IDs. The reports span November 13, 2015 through July 25, 2024 (UTC). There are 232 rows with an empty description. The snapshot is a sample of the issue tracker, with variable coverage across time.

The mapping CSV contains 9,238 rows. After trimming whitespace and skipping 30 rows with malformed target IDs, the remaining rows produce 12,511 links, or 12,504 distinct query-target pairs. The counts below are mutually exclusive. The baseline uses the same repository and requires the target to be strictly older than its query.

| Outcome | Pairs |
| --- | ---: |
| Self-link | 19 |
| Endpoint missing from the issue snapshot | 11,889 |
| Target is as new as or newer than query | 333 |
| Both endpoints present and target is older | 263 |

The 263 structurally eligible pairs cover 255 queries. Eight queries have two mapped targets. These counts measure join and date eligibility. Confirmation is a separate labeling step.

## Label spot check

I took six evenly spaced entries from the eligible list sorted by query and target ID and checked both issue pages and the query comments. The sample is useful for finding failure modes. It is too small to estimate the full label error rate.

| Query → target | Finding |
| --- | --- |
| [#106895](https://github.com/microsoft/vscode/issues/106895#issuecomment-948082510) → #103477 | Explicit duplicate comment |
| [#121691](https://github.com/microsoft/vscode/issues/121691#issuecomment-822844365) → #121654 | Explicit duplicate command |
| [#136958](https://github.com/microsoft/vscode/issues/136958) → [#134701](https://github.com/microsoft/vscode/issues/134701) | No matching evidence. The reports describe different behavior. |
| [#165188](https://github.com/microsoft/vscode/issues/165188#issuecomment-1338089097) → #147718 | Explicit duplicate comment |
| [#187165](https://github.com/microsoft/vscode/issues/187165#issuecomment-1655738738) → #126209 | Explicit duplicate command |
| [#218628](https://github.com/microsoft/vscode/issues/218628) → [#214626](https://github.com/microsoft/vscode/issues/214626) | Related by a cross-reference. The thread gives no explicit duplicate judgment. |

## Import and evaluation rules

Normalize report IDs and UTC timestamps, deduplicate issue rows by ID, and keep the link judgments separate from ranking inputs. Record malformed mapping rows and missing endpoints. The report table uses Issue id, Summary, Created, and Description for this project. The mappings table holds the alleged original under Issue id and the queries under Duplicates. Source code must treat the lists as data. Use the date filter even when issue numbers appear to increase with time.

Preserve confirmed, unconfirmed, and rejected judgments in the audit output. Promote only confirmed links into the held-out benchmark. Keep the known duplicate groups together when splitting. Leave comments, duplicate flags, and explicit duplicate references out of ranker inputs. The archived reports may reflect later edits, which is a limitation of the snapshot.

## Offline fixture

The [synthetic fixture](../tests/fixtures/issues.json) has one older duplicate, one older distractor, and one future report. From the repository root, parse it using only the Python standard library.

    python -m json.tool tests/fixtures/issues.json

For the learning exercise, compare #165188 → #147718 with #218628 → #214626. Write one sentence explaining what evidence you would require before counting a related report as a positive match.
