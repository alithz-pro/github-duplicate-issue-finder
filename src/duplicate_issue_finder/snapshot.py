"""Normalize local issue sources and write deterministic snapshot files."""

import ast
import csv
import json
import re
from collections import Counter
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from io import TextIOWrapper
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO
from zipfile import BadZipFile, ZipFile

SCHEMA_VERSION = 1
REPOSITORY_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")
DUPLICATE_MARKER = re.compile(
    r"^\s*(?:/duplicate\b|(?:this is a )?duplicate of\b)", re.IGNORECASE
)


def import_snapshot(
    output: Path,
    *,
    fixture: Path | None,
    issues_path: Path | None,
    links_path: Path | None,
    repository: str | None,
) -> dict[str, int]:
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")

    counts: Counter[str] = Counter()
    if fixture is not None:
        source = json.loads(fixture.read_text(encoding="utf-8-sig"))
        if (
            not isinstance(source, dict)
            or source.get("schema_version") != SCHEMA_VERSION
        ):
            raise ValueError("unsupported fixture schema version")
        repository = source.get("repository")
        issue_rows = _fixture_records(source, "issues")
        links = _fixture_links(_fixture_records(source, "duplicate_links"), counts)
        label_status = "confirmed"
    else:
        if issues_path is None or links_path is None:
            raise ValueError("GitBugs imports require issues and links files")
        issue_rows = _gitbugs_issues(issues_path)
        links = _gitbugs_links(links_path, counts)
        label_status = "unconfirmed"

    if not isinstance(repository, str) or not REPOSITORY_NAME.fullmatch(repository):
        raise ValueError("repository must be in owner/name form")

    issues = _normalize_issues(issue_rows, repository, counts)
    dates = {
        issue["number"]: datetime.fromisoformat(issue["created_at"]) for issue in issues
    }
    judgments = []
    for query, target in sorted(set(links)):
        if query == target:
            counts["self_links"] += 1
        elif query not in dates or target not in dates:
            counts["missing_endpoints"] += 1
        elif dates[target] >= dates[query]:
            counts["non_earlier_targets"] += 1
        else:
            judgments.append({"query": query, "target": target, "status": label_status})

    counts["issues"] = len(issues)
    counts["judgments"] = len(judgments)
    _write_snapshot(output, repository, issues, judgments, dict(counts))
    return dict(counts)


def _fixture_records(source: dict, key: str) -> list[dict]:
    records = source.get(key)
    if not isinstance(records, list) or not all(
        isinstance(record, dict) for record in records
    ):
        raise ValueError(f"fixture {key} must be a list of objects")
    return records


def _issue_number(value: object) -> int:
    number = str(value).strip()
    if not re.fullmatch(r"[0-9]+", number) or int(number) < 1:
        raise ValueError("expected a positive integer issue number")
    return int(number)


def _normalize_issues(
    records: Iterable[dict], repository: str, counts: Counter[str]
) -> list[dict]:
    normalized = {}
    for index, row in enumerate(records, start=1):
        source_url = str(row.get("url") or "")
        pull_request = row.get("pull_request")
        if (
            isinstance(pull_request, dict)
            or pull_request is True
            or "/pull/" in source_url
        ):
            counts["pull_requests"] += 1
            continue
        try:
            number = _issue_number(row.get("number"))
            title = row.get("title")
            if not isinstance(title, str) or not title.strip():
                raise ValueError("issue title must be nonempty text")
            body = row.get("body")
            if body is not None and not isinstance(body, str):
                raise ValueError("issue body must be text")
            raw_date = row.get("created_at")
            if not isinstance(raw_date, str):
                raise ValueError("creation timestamp must be text")
            created = datetime.fromisoformat(raw_date.strip())
            if created.utcoffset() is None:
                raise ValueError("creation timestamp must include a time zone")
        except ValueError as error:
            raise ValueError(f"issue row {index}: {error}") from error

        clean_body = "\n".join(
            line
            for line in (body or "").splitlines()
            if not DUPLICATE_MARKER.match(line)
        ).strip()
        issue = {
            "number": number,
            "title": title.strip(),
            "body": clean_body,
            "created_at": created.astimezone(UTC).isoformat().replace("+00:00", "Z"),
            "url": source_url or f"https://github.com/{repository}/issues/{number}",
        }
        if number in normalized:
            if normalized[number] != issue:
                raise ValueError(f"conflicting issue rows for #{number}")
            counts["repeated_issues"] += 1
        normalized[number] = issue
    return [normalized[number] for number in sorted(normalized)]


@contextmanager
def _open_issue_csv(path: Path) -> Iterator[TextIO]:
    if path.suffix.lower() != ".zip":
        with path.open(encoding="utf-8-sig", newline="") as table:
            yield table
        return

    try:
        with ZipFile(path) as archive:
            names = [name for name in archive.namelist() if name == "vscode_bugs.csv"]
            if len(names) != 1:
                raise ValueError("GitBugs archive must contain one vscode_bugs.csv")
            with (
                archive.open(names[0]) as member,
                TextIOWrapper(member, encoding="utf-8-sig", newline="") as table,
            ):
                yield table
    except BadZipFile as error:
        raise ValueError(f"invalid GitBugs ZIP: {path}") from error


def _read_csv(table: TextIO, fields: set[str]) -> Iterator[dict]:
    rows = csv.DictReader(table)
    if rows.fieldnames is None or not fields.issubset(rows.fieldnames):
        raise ValueError(f"CSV must include these columns: {', '.join(sorted(fields))}")
    for row in rows:
        if None in row or any(row[field] is None for field in fields):
            raise ValueError(f"wrong number of columns near CSV line {rows.line_num}")
        yield row


def _gitbugs_issues(path: Path) -> Iterator[dict]:
    previous_limit = csv.field_size_limit(1_000_000)
    try:
        with _open_issue_csv(path) as table:
            for row in _read_csv(
                table, {"Issue id", "Summary", "Description", "Created"}
            ):
                yield {
                    "number": row["Issue id"],
                    "title": row["Summary"],
                    "body": row["Description"],
                    "created_at": row["Created"],
                    "url": row.get("URL"),
                }
    except csv.Error as error:
        raise ValueError(f"invalid issue CSV: {error}") from error
    finally:
        csv.field_size_limit(previous_limit)


def _gitbugs_links(path: Path, counts: Counter[str]) -> Iterator[tuple[int, int]]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as table:
            for row in _read_csv(table, {"Issue id", "Duplicates"}):
                try:
                    target = _issue_number(row["Issue id"])
                    queries = ast.literal_eval(row["Duplicates"])
                    if not isinstance(queries, list):
                        raise ValueError("expected a list of issue numbers")
                except (ValueError, SyntaxError):
                    counts["invalid_mapping_rows"] += 1
                    continue
                for query in queries:
                    try:
                        yield _issue_number(query), target
                    except ValueError:
                        counts["invalid_query_values"] += 1
    except csv.Error as error:
        raise ValueError(f"invalid duplicate links CSV: {error}") from error


def _fixture_links(
    records: Iterable[dict], counts: Counter[str]
) -> Iterator[tuple[int, int]]:
    for row in records:
        try:
            yield _issue_number(row.get("query")), _issue_number(row.get("target"))
        except ValueError:
            counts["invalid_mapping_rows"] += 1


def _write_snapshot(
    output: Path,
    repository: str,
    issues: list[dict],
    judgments: list[dict],
    counts: dict[str, int],
) -> None:
    metadata = {"schema_version": SCHEMA_VERSION, "repository": repository}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".snapshot-", dir=output.parent) as temp:
        staging = Path(temp) / "snapshot"
        staging.mkdir()
        for name, payload in (
            ("issues.json", {**metadata, "issues": issues}),
            ("judgments.json", {**metadata, "judgments": judgments}),
            ("manifest.json", {**metadata, "counts": counts}),
        ):
            with (staging / name).open("w", encoding="utf-8", newline="\n") as file:
                json.dump(payload, file, ensure_ascii=False, indent=2, sort_keys=True)
                file.write("\n")
        if output.exists():
            raise FileExistsError(f"output already exists: {output}")
        staging.rename(output)
