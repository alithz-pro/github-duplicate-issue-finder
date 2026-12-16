import argparse
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from duplicate_issue_finder.search import load_issues, parse_timestamp, rank_issues
from duplicate_issue_finder.snapshot import import_snapshot


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="duplicate-issues",
        description="Find older GitHub issues that may describe the same problem.",
    )
    commands = parser.add_subparsers(dest="command")
    importer = commands.add_parser(
        "import-snapshot",
        help="Normalize local issues and duplicate links for offline use.",
    )
    sources = importer.add_mutually_exclusive_group(required=True)
    sources.add_argument("--fixture", type=Path, help="Synthetic fixture JSON.")
    sources.add_argument("--issues", type=Path, help="GitBugs issue CSV or ZIP.")
    importer.add_argument("--links", type=Path, help="GitBugs duplicate links CSV.")
    importer.add_argument("--repository", help="Source repository as owner/name.")
    importer.add_argument(
        "--output", type=Path, required=True, help="New output directory."
    )
    search = commands.add_parser("search", help="Rank earlier issues from a snapshot.")
    search.add_argument(
        "--snapshot", type=Path, required=True, help="Snapshot directory."
    )
    search.add_argument("--title", required=True, help="Draft issue title.")
    search.add_argument("--body", default="", help="Optional draft description.")
    search.add_argument("--before", help="Query time with time zone. Defaults to now.")
    search.add_argument(
        "--exclude-issue", type=int, help="Issue number to omit during replay."
    )
    search.add_argument("--ranker", choices=("bm25", "semantic"), default="bm25")
    search.add_argument(
        "--cache-dir", type=Path, help="Semantic model and vector cache."
    )
    search.add_argument(
        "--offline", action="store_true", help="Use cached model files."
    )

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "search":
        return _search(args, search)
    if args.fixture and (args.links or args.repository):
        importer.error("--fixture supplies its own links and repository")
    if args.issues and not (args.links and args.repository):
        importer.error("--issues requires --links and --repository")

    try:
        counts = import_snapshot(
            args.output,
            fixture=args.fixture,
            issues_path=args.issues,
            links_path=args.links,
            repository=args.repository,
        )
    except (OSError, ValueError) as error:
        importer.exit(1, f"Unable to import snapshot: {error}\n")
    print(
        f"Imported {counts['issues']} issues and {counts['judgments']} judgments to {args.output}"
    )
    return 0


def _search(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if args.ranker == "bm25" and (args.cache_dir is not None or args.offline):
        parser.error("--cache-dir and --offline require --ranker semantic")
    try:
        before = (
            parse_timestamp(args.before)
            if args.before is not None
            else datetime.now(UTC)
        )
        snapshot = args.snapshot / "issues.json"
        query = f"{args.title}\n{args.body}"
        filters = {"before": before, "exclude_issue": args.exclude_issue}
        if args.ranker == "semantic":
            from duplicate_issue_finder.semantic import DEFAULT_CACHE, SemanticIndex

            index = SemanticIndex(
                snapshot, args.cache_dir or DEFAULT_CACHE, offline=args.offline
            )
            results = index.rank(query, **filters)
            score_label = "cosine"
        else:
            results = rank_issues(load_issues(snapshot), query, **filters)
            score_label = "BM25"
    except ModuleNotFoundError:
        if args.ranker != "semantic":
            raise
        parser.exit(
            1,
            "Semantic search needs uv run --locked --with-requirements requirements-semantic.txt.\n",
        )
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"Unable to search snapshot: {error}\n")

    if not results:
        print("No matching earlier issues.")
    for rank, (issue, score) in enumerate(results, start=1):
        print(f"{rank}. #{issue.number} {issue.title} ({score_label} {score:.3f})")
        print(f"   {issue.url}")
        excerpt = " ".join(issue.body.split())
        if len(excerpt) > 160:
            excerpt = excerpt[:159].rstrip() + "…"
        if excerpt:
            print(f"   {excerpt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
