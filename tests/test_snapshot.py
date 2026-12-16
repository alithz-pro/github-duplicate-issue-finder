import json
from pathlib import Path
from zipfile import ZipFile

from duplicate_issue_finder.__main__ import main


def test_fixture_import_keeps_judgments_out_of_ranking_input(tmp_path: Path) -> None:
    fixture = tmp_path / "fixture.json"
    fixture.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "repository": "acme/editor",
                "issues": [
                    {
                        "number": " 2 ",
                        "title": "Blank preview",
                        "body": "This happens on tab switch.\r\n/duplicate #1",
                        "created_at": "2024-01-02T03:30:00+03:30",
                    },
                    {
                        "number": 1,
                        "title": "Preview disappears",
                        "created_at": "2024-01-01T00:00:00Z",
                        "duplicate_closing_comment": "Duplicate of #5",
                    },
                    {"number": 3, "pull_request": {}},
                    {
                        "number": 4,
                        "title": "Later preview issue",
                        "created_at": "2024-01-03T00:00:00Z",
                    },
                ],
                "duplicate_links": [
                    {"query": 2, "target": 1},
                    {"query": 2, "target": 2},
                    {"query": 2, "target": 3},
                    {"query": 2, "target": 4},
                ],
            }
        ),
        encoding="utf-8",
    )

    outputs = [tmp_path / "first", tmp_path / "second"]
    for output in outputs:
        assert (
            main(
                ["import-snapshot", "--fixture", str(fixture), "--output", str(output)]
            )
            == 0
        )

    first, second = outputs
    for name in ("issues.json", "judgments.json", "manifest.json"):
        assert (first / name).read_bytes() == (second / name).read_bytes()

    issues = json.loads((first / "issues.json").read_text(encoding="utf-8"))["issues"]
    assert [issue["number"] for issue in issues] == [1, 2, 4]
    assert set(issues[0]) == {"number", "title", "body", "created_at", "url"}
    assert issues[1]["created_at"] == "2024-01-02T00:00:00Z"
    assert issues[1]["body"] == "This happens on tab switch."
    judgments = json.loads((first / "judgments.json").read_text(encoding="utf-8"))[
        "judgments"
    ]
    assert judgments == [{"query": 2, "target": 1, "status": "confirmed"}]
    manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["counts"] == {
        "issues": 3,
        "judgments": 1,
        "missing_endpoints": 1,
        "non_earlier_targets": 1,
        "pull_requests": 1,
        "self_links": 1,
    }


def test_gitbugs_zip_keeps_provisional_labels_unconfirmed(tmp_path: Path) -> None:
    issues = tmp_path / "reports.zip"
    with ZipFile(issues, "w") as archive:
        archive.writestr("__MACOSX/._vscode_bugs.csv", b"metadata")
        archive.writestr(
            "vscode_bugs.csv",
            "Issue id,Summary,Description,Created\n"
            "1,Old report,,2024-01-01T00:00:00+00:00\n"
            "1,Old report,,2024-01-01T00:00:00+00:00\n"
            "2,New report,Same behavior,2024-01-02T00:00:00+00:00\n",
        )
    links = tmp_path / "links.csv"
    links.write_text(
        "Issue id,Duplicates\n 1 ,\"['2', '2', 'invalid']\"\n1.,[]\n", encoding="utf-8"
    )
    output = tmp_path / "snapshot"

    assert (
        main(
            [
                "import-snapshot",
                "--issues",
                str(issues),
                "--links",
                str(links),
                "--repository",
                "microsoft/vscode",
                "--output",
                str(output),
            ]
        )
        == 0
    )

    judgments = json.loads((output / "judgments.json").read_text(encoding="utf-8"))[
        "judgments"
    ]
    assert judgments == [{"query": 2, "target": 1, "status": "unconfirmed"}]
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["counts"]["repeated_issues"] == 1
    assert manifest["counts"]["invalid_mapping_rows"] == 1
    assert manifest["counts"]["invalid_query_values"] == 1
