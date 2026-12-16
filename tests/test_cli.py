import subprocess
import sys


def test_module_help() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "duplicate_issue_finder", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert "usage: duplicate-issues" in result.stdout
    assert "Find older GitHub issues" in result.stdout
