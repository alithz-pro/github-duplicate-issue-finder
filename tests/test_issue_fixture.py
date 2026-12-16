import json
from datetime import datetime
from pathlib import Path


def test_offline_fixture_includes_a_duplicate_and_an_ineligible_future_issue() -> None:
    fixture_path = Path(__file__).parent / "fixtures" / "issues.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    issues = {issue["number"]: issue for issue in fixture["issues"]}
    [link] = fixture["duplicate_links"]
    query = issues[link["query"]]
    target = issues[link["target"]]
    query_date = datetime.fromisoformat(query["created_at"])
    target_date = datetime.fromisoformat(target["created_at"])

    assert len(issues) == len(fixture["issues"]) == 4
    assert target_date < query_date
    assert any(
        target_date < datetime.fromisoformat(issue["created_at"]) < query_date
        for issue in issues.values()
    )
    assert any(
        datetime.fromisoformat(issue["created_at"]) > query_date
        for issue in issues.values()
    )
