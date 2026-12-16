"""Rank earlier issues from a local snapshot with BM25."""

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from math import fsum, log1p
from pathlib import Path

from duplicate_issue_finder.snapshot import SCHEMA_VERSION

_TOKEN = re.compile(r"\w+")
_K1 = 1.2
_B = 0.75


@dataclass(frozen=True)
class Issue:
    number: int
    title: str
    body: str
    created_at: datetime
    url: str


def parse_timestamp(value: str) -> datetime:
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("timestamp must include a time zone, such as Z or +00:00")
    return timestamp


def load_issues(path: Path) -> list[Issue]:
    return parse_issues(path.read_text(encoding="utf-8"))


def parse_issues(text: str) -> list[Issue]:
    snapshot = json.loads(text)
    if (
        not isinstance(snapshot, dict)
        or snapshot.get("schema_version") != SCHEMA_VERSION
    ):
        raise ValueError("unsupported issue snapshot schema version")
    records = snapshot.get("issues")
    if not isinstance(records, list):
        raise ValueError("issue snapshot is missing its issues list")
    try:
        return [
            Issue(
                number=row["number"],
                title=row["title"],
                body=row["body"],
                created_at=parse_timestamp(row["created_at"]),
                url=row["url"],
            )
            for row in records
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid issue record: {error}") from error


def rank_issues(
    issues: list[Issue],
    query: str,
    *,
    before: datetime,
    exclude_issue: int | None = None,
    limit: int = 5,
) -> list[tuple[Issue, float]]:
    terms = set(_TOKEN.findall(query.casefold()))
    if not terms:
        raise ValueError("query must contain at least one word or identifier")

    documents = []
    document_frequency: Counter[str] = Counter()
    for issue in issues:
        if issue.created_at >= before or issue.number == exclude_issue:
            continue
        tokens = _TOKEN.findall(f"{issue.title}\n{issue.body}".casefold())
        counts = Counter(tokens)
        matching = counts.keys() & terms
        document_frequency.update(matching)
        documents.append((issue, len(tokens), counts, matching))

    if not document_frequency:
        return []

    size = len(documents)
    average_length = sum(length for _, length, _, _ in documents) / size
    idf = {
        term: log1p((size - frequency + 0.5) / (frequency + 0.5))
        for term, frequency in document_frequency.items()
    }
    results = []
    for issue, length, counts, matching in documents:
        if matching:
            normalization = _K1 * (1 - _B + _B * length / average_length)
            score = fsum(
                idf[term] * counts[term] * (_K1 + 1) / (counts[term] + normalization)
                for term in sorted(matching)
            )
            results.append((issue, score))
    results.sort(key=lambda result: (-result[1], result[0].number))
    return results[:limit]
