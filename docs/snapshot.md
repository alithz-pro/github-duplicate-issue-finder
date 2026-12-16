# Offline snapshot

Use the [corpus audit](data.md) to download the pinned VS Code issue archive and duplicate link CSV. The import needs only those local files. It does not call GitHub.

```shell
uv run --locked duplicate-issues import-snapshot --issues data/vscode_bugs.csv.zip --links data/vscode_bugs-combined.csv --repository microsoft/vscode --output data/vscode-snapshot
```

The output directory must be new. A successful import writes three UTF-8 JSON files with the same schema version and repository.

| File | Contents |
| --- | --- |
| `issues.json` | Issues sorted by number, with title, body, UTC creation time, and URL. Search reads this file. |
| `judgments.json` | Eligible query and target numbers, sorted by pair, and label status. GitBugs labels remain `unconfirmed` until they are checked against source evidence. |
| `manifest.json` | Counts, including rows excluded for missing endpoints, self-links, and non-earlier targets. Zero-count exclusions can be absent. |

The importer retains future issues in the corpus so different queries can have different candidates. At search time, a query must see only issues filed earlier than it. Judges and duplicate links stay outside ranking inputs. The importer drops dedicated `/duplicate` and `Duplicate of` lines from the body. Historical edits and less explicit references can still appear in the upstream text.

The importer excludes records identified as pull requests by explicit metadata or a pull-request URL. The pinned GitBugs CSV has neither field, so its upstream selection determines which reports are present. Identical repeated issue rows collapse to one. Inconsistent rows for the same issue fail the import with the issue number.

For the fixture exercise, inspect issue `24` in `issues.json`, then find its target number in `judgments.json`. The corpus also contains issue `30`, which was filed later. Explain why a ranking for issue `24` must exclude it even though its title is similar.
