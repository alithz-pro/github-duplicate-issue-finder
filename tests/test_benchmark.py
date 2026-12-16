import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from duplicate_issue_finder.benchmark import (
    Case,
    evaluate,
    load_cases,
    reciprocal_rank_fusion,
    score_ranking,
)
from duplicate_issue_finder.search import Issue


def test_hand_scored_ranking_metrics() -> None:
    scores = score_ranking([1, 2, 3, 4, 5, 6], frozenset({1, 5, 6}))
    assert scores == {"hit_at_1": 1, "recall_at_5": 2 / 3, "reciprocal_rank": 1}
    scores = score_ranking([1, 2, 3, 4, 5, 6], frozenset({5}))
    assert scores == {"hit_at_1": 0, "recall_at_5": 1, "reciprocal_rank": 1 / 5}
    scores = score_ranking([1, 2, 3, 4, 5, 6], frozenset({6}))
    assert scores == {"hit_at_1": 0, "recall_at_5": 0, "reciprocal_rank": 1 / 6}
    scores = score_ranking([1, 2, 3, 4, 5], frozenset({6}))
    assert scores == {"hit_at_1": 0, "recall_at_5": 0, "reciprocal_rank": 0}


def test_fusion_combines_rank_contributions_and_breaks_ties_by_issue_number() -> None:
    # Issue 1 gains 1/61 + 1/63 and narrowly beats issue 2 at 2/62.
    assert reciprocal_rank_fusion([3, 2, 1], [1, 2, 4]) == [1, 2, 3, 4]
    assert reciprocal_rank_fusion([3], [2]) == [2, 3]
    assert reciprocal_rank_fusion([], [4, 2]) == [4, 2]


def test_protocol_prevents_duplicate_groups_crossing_splits() -> None:
    protocol = {
        "protocol_version": 1,
        "queries": [[10, 1, "dev", {"1": 99}], [11, 1, "test", {"1": 98}]],
    }
    with pytest.raises(ValueError, match="crosses benchmark splits"):
        load_cases(protocol, "dev")
    protocol["queries"][1][1] = 2
    with pytest.raises(ValueError, match="multiple duplicate groups"):
        load_cases(protocol, "dev")


def test_frozen_protocol_matches_the_reported_sample_sizes() -> None:
    path = Path(__file__).parents[1] / "benchmarks" / "vscode-v1.json"
    protocol = json.loads(path.read_text(encoding="utf-8"))
    selection = protocol["selection"]
    assert len(load_cases(protocol, "dev")) == selection["dev_queries"] == 3
    assert len(load_cases(protocol, "test")) == selection["test_queries"] == 6
    assert selection["reviewed_queries"] == (
        3
        + 6
        + selection["no_explicit_matching_maintainer_comment"]
        + selection["direct_cross_reference_in_snapshot"]
    )


def test_replay_excludes_the_query_same_time_and_future_reports() -> None:
    def row(number: int, day: int) -> Issue:
        return Issue(
            number, "Preview blank", "", datetime(2024, 1, day, tzinfo=UTC), ""
        )

    issues = [row(1, 1), row(2, 1), row(3, 2), row(4, 2), row(5, 3)]

    def verify_candidates(candidates: list[Issue], query: Issue) -> list[int]:
        assert query.number == 3
        assert [issue.number for issue in candidates] == [1, 2]
        return [2, 1]

    report = evaluate(issues, [Case(3, frozenset({1}))], rank=verify_candidates)
    assert report["queries"] == 1
    assert report["recall_at_5"] == 1
    assert report["mrr"] == 0.5
    assert report["per_query"][0]["eligible_candidates"] == 2
    timed = evaluate(
        issues, [Case(3, frozenset({1}))], rank=verify_candidates, measure_latency=True
    )
    assert timed["per_query"][0]["first_known_rank"] == 2
    assert timed["median_latency_ms"] == timed["per_query"][0]["latency_ms"] >= 0
    for ineligible in (3, 4, 5, 6):
        with pytest.raises(ValueError, match="ineligible targets"):
            evaluate(issues, [Case(3, frozenset({ineligible}))], rank=verify_candidates)
