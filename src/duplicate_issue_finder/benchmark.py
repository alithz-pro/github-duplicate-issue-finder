"""Replay frozen duplicate judgments and report ranking metrics."""

import argparse
import json
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from duplicate_issue_finder.search import Issue, load_issues, rank_issues

_SPLITS = ("dev", "test")
RRF_K = 60


@dataclass(frozen=True)
class Case:
    query: int
    targets: frozenset[int]


def score_ranking(orders: Sequence[int], targets: frozenset[int]) -> dict[str, float]:
    if not targets:
        raise ValueError("a benchmark query must have at least one known target")
    first = next((rank for rank, issue in enumerate(orders, 1) if issue in targets), 0)
    return {
        "hit_at_1": float(first == 1),
        "recall_at_5": len(targets.intersection(orders[:5])) / len(targets),
        "reciprocal_rank": 1 / first if first else 0.0,
    }


def load_cases(protocol: dict, split: str) -> list[Case]:
    if not isinstance(protocol, dict) or protocol.get("protocol_version") != 1:
        raise ValueError("unsupported benchmark protocol version")
    seen_queries: set[int] = set()
    group_splits: dict[int, str] = {}
    issue_groups: dict[int, int] = {}
    cases = []
    for row in protocol["queries"]:
        query, group, assigned, evidence = row
        if query in seen_queries or assigned not in _SPLITS or not evidence:
            raise ValueError(f"invalid benchmark row for query #{query}")
        seen_queries.add(query)
        if group_splits.setdefault(group, assigned) != assigned:
            raise ValueError(f"duplicate group #{group} crosses benchmark splits")
        targets = frozenset(int(number) for number in evidence)
        for issue in targets | {query}:
            if issue_groups.setdefault(issue, group) != group:
                raise ValueError(f"issue #{issue} appears in multiple duplicate groups")
        if assigned == split:
            cases.append(Case(query, targets))
    if not cases:
        raise ValueError(f"benchmark split {split!r} has no queries")
    return cases


def _rank_bm25(candidates: list[Issue], query: Issue) -> list[int]:
    return [
        issue.number
        for issue, _ in rank_issues(
            candidates,
            f"{query.title}\n{query.body}",
            before=query.created_at,
            limit=len(candidates),
        )
    ]


def reciprocal_rank_fusion(*rankings: Sequence[int]) -> list[int]:
    scores: dict[int, float] = defaultdict(float)
    for ranking in rankings:
        for position, issue in enumerate(ranking, start=1):
            scores[issue] += 1 / (RRF_K + position)
    return sorted(scores, key=lambda issue: (-scores[issue], issue))


def evaluate(
    issues: list[Issue],
    cases: list[Case],
    rank: Callable[[list[Issue], Issue], list[int]] = _rank_bm25,
    *,
    measure_latency: bool = False,
) -> dict:
    if not cases:
        raise ValueError("evaluation requires at least one query")
    by_id = {issue.number: issue for issue in issues}
    results = []
    for case in cases:
        query = by_id.get(case.query)
        if query is None:
            raise ValueError(
                f"benchmark query #{case.query} is missing from the corpus"
            )
        candidates = [
            issue
            for issue in issues
            if issue.number != query.number and issue.created_at < query.created_at
        ]
        eligible = {issue.number for issue in candidates}
        if not case.targets <= eligible:
            raise ValueError(f"benchmark query #{case.query} has ineligible targets")
        started = perf_counter()
        ranking = rank(candidates, query)
        elapsed_ms = (perf_counter() - started) * 1000
        if len(set(ranking)) != len(ranking) or not set(ranking) <= eligible:
            raise ValueError(
                f"ranker returned invalid candidates for query #{case.query}"
            )
        row = {
            "query": query.number,
            "known_targets": sorted(case.targets),
            "eligible_candidates": len(candidates),
            "top_five": ranking[:5],
            **score_ranking(ranking, case.targets),
        }
        if measure_latency:
            row["first_known_rank"] = next(
                (
                    position
                    for position, issue in enumerate(ranking, 1)
                    if issue in case.targets
                ),
                None,
            )
            row["latency_ms"] = elapsed_ms
        results.append(row)
    report = {
        "queries": len(results),
        "hit_at_1": mean(row["hit_at_1"] for row in results),
        "recall_at_5": mean(row["recall_at_5"] for row in results),
        "mrr": mean(row["reciprocal_rank"] for row in results),
        "per_query": results,
    }
    if measure_latency:
        report["median_latency_ms"] = median(row["latency_ms"] for row in results)
    return report


def _compare(
    snapshot: Path, cache_dir: Path | None, offline: bool, cases: list[Case]
) -> dict:
    from duplicate_issue_finder.semantic import (
        DEFAULT_CACHE,
        MODEL_REVISION,
        SemanticIndex,
    )

    index = SemanticIndex(snapshot, cache_dir or DEFAULT_CACHE, offline=offline)
    setup_started = perf_counter()
    cached_rows = len(index.vectors)
    next(iter(index.encoder(["Warm up the local issue encoder"])))
    setup_seconds = perf_counter() - setup_started

    def semantic(candidates: list[Issue], query: Issue) -> list[int]:
        return [
            issue.number
            for issue, _ in index.rank(
                f"{query.title}\n{query.body}",
                before=query.created_at,
                exclude_issue=query.number,
                limit=len(candidates),
            )
        ]

    def hybrid(candidates: list[Issue], query: Issue) -> list[int]:
        return reciprocal_rank_fusion(
            _rank_bm25(candidates, query), semantic(candidates, query)
        )

    return {
        "model_revision": MODEL_REVISION,
        "rrf_k": RRF_K,
        "semantic_setup_seconds": setup_seconds,
        "cached_issue_vectors": cached_rows,
        "latency_condition": "warm model and in-memory vectors; ranker call only",
        "rankers": {
            name: evaluate(index.issues, cases, rank, measure_latency=True)
            for name, rank in (
                ("bm25", _rank_bm25),
                ("semantic", semantic),
                ("hybrid", hybrid),
            )
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--split", choices=_SPLITS, default="dev")
    parser.add_argument("--compare", action="store_true", help="Run all three rankers.")
    parser.add_argument(
        "--cache-dir", type=Path, help="Semantic model and vector cache."
    )
    parser.add_argument(
        "--offline", action="store_true", help="Use cached model files."
    )
    args = parser.parse_args(argv)
    if not args.compare and (args.cache_dir is not None or args.offline):
        parser.error("--cache-dir and --offline require --compare")
    try:
        protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
        cases = load_cases(protocol, args.split)
        selection = protocol["selection"]
        issues_path = args.snapshot / "issues.json"
        with issues_path.open("rb") as file:
            if file_digest(file, "sha256").hexdigest() != protocol["issues_sha256"]:
                raise ValueError(
                    "issues.json does not match the frozen benchmark corpus"
                )
        if args.compare:
            report = _compare(issues_path, args.cache_dir, args.offline, cases)
        else:
            report = {"ranker": "bm25", **evaluate(load_issues(issues_path), cases)}
    except ModuleNotFoundError:
        if not args.compare:
            raise
        parser.exit(
            1,
            "Comparison needs uv run --locked --with-requirements requirements-semantic.txt.\n",
        )
    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Unable to run benchmark: {error}\n")

    print(
        json.dumps(
            {
                "split": args.split,
                "selection": selection,
                **report,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
