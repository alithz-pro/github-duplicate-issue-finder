import argparse
from collections.abc import Sequence
from pathlib import Path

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

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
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


if __name__ == "__main__":
    raise SystemExit(main())
