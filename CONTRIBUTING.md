# Contributing

## Branches

`main` is the default branch and holds releases. `develop` integrates work for the next release. Start feature, fix, and documentation branches from `develop` and open their pull requests back into `develop`.

Pick a ready issue from the current sprint and read its acceptance criteria. Move it to **In Progress** when you start. With a clean working tree, run `git switch develop`, `git pull --ff-only origin develop`, and `git switch -c feat/4-bm25-cli`. Use one branch and PR per issue.

## Review and merge

Commit each independently reviewable change. Use a message like `feat: rank candidates with BM25` and explain the reason or tradeoff in the body. Review `git diff --staged` before committing.

Open the PR with `gh pr create --base develop`, reference the issue with `Tracks #4`, and record what you verified. For experiments, include the dataset or fixture and what you observed. Move the issue to **In Review**. After review and passing checks, use **Rebase and merge**. Delete the topic branch, close the accepted issue, and move it to **Done**. GitHub’s issue-closing keywords apply when a PR targets the default branch.

For the learning exercise, predict what will happen on a small example and write down what the test or benchmark showed.

## Releases

Open the release PR from `develop` into `main`. Review the changes, run checks, and use **Create a merge commit** to preserve the `develop` commits. Tag the release on `main`. Bring the release merge back into `develop` with a fast-forward when possible, or open a sync PR if it has advanced. Keep both long-lived branches.
