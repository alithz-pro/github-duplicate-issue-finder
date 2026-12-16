from datetime import UTC, datetime
from pathlib import Path

import pytest

from duplicate_issue_finder.__main__ import main
from duplicate_issue_finder.search import Issue, load_issues, rank_issues


def test_title_only_cli_search_uses_the_offline_snapshot(
    tmp_path: Path, capsys
) -> None:
    fixture = Path(__file__).parent / "fixtures" / "issues.json"
    output = tmp_path / "snapshot"
    main(["import-snapshot", "--fixture", str(fixture), "--output", str(output)])
    assert [issue.number for issue in load_issues(output / "issues.json")] == [
        12,
        18,
        24,
        30,
    ]
    (output / "judgments.json").unlink()
    capsys.readouterr()

    assert (
        main(
            [
                "search",
                "--snapshot",
                str(output),
                "--title",
                "Markdown preview goes blank when switching tabs",
                "--before",
                "2024-01-08T11:00:00Z",
            ]
        )
        == 0
    )
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("1. #12 Preview goes blank")
    assert lines[1].strip() == "https://example.invalid/acme/draftpad/issues/12"
    assert "Open a Markdown preview" in lines[2]
    assert lines[3].startswith("2. #18")
    assert len(lines) == 6


def test_ties_and_corpus_statistics_ignore_ineligible_issues() -> None:
    earlier = datetime(2024, 1, 1, tzinfo=UTC)
    query_time = datetime(2024, 1, 2, tzinfo=UTC)
    base = [Issue(number, "Preview blank", "", earlier, "") for number in (2, 1)]
    no_overlap = Issue(8, "Different report", "", earlier, "")
    expected = rank_issues([*base, no_overlap], "blank", before=query_time)
    assert [issue.number for issue, _ in expected] == [1, 2]
    assert expected[0][1] == expected[1][1]

    ineligible = [
        Issue(3, "blank blank blank", "", query_time, ""),
        Issue(4, "blank blank blank", "", earlier, ""),
    ]
    assert (
        rank_issues(
            [*base, no_overlap, *ineligible],
            "blank",
            before=query_time,
            exclude_issue=4,
        )
        == expected
    )


def test_empty_index_and_empty_queries(tmp_path: Path, capsys) -> None:
    (tmp_path / "issues.json").write_text(
        '{"schema_version": 1, "issues": []}', encoding="utf-8"
    )
    command = ["search", "--snapshot", str(tmp_path), "--title"]
    assert main([*command, "preview"]) == 0
    assert capsys.readouterr().out == "No matching earlier issues.\n"

    with pytest.raises(SystemExit) as exc:
        main([*command, " "])
    assert exc.value.code == 1
    assert "at least one word or identifier" in capsys.readouterr().err
