# Contributing

Pick a GitHub issue from the current iteration, read its acceptance criteria, and move it to **In Progress** when you start. Use one branch and PR per issue. For example, when starting issue 4 with a clean working tree, run `git switch main`, `git pull --ff-only`, and `git switch -c feat/4-bm25-cli`.

Commit each independently reviewable change. Use a message like `feat: rank candidates with BM25` and add a body when you need to explain the reason or a design tradeoff. Review `git diff --staged` before committing.

Open a pull request with `Closes #4`, summarize why the change is needed, and record the commands you ran. If the change affects the experiment, include the dataset or fixture and what you observed. Move the issue to **In Review** and use **Rebase and merge** after review and passing checks. Delete the branch after merging and move the issue to **Done**.

For a learning exercise, make a prediction with a small example and write down what the test or benchmark showed. That gives the reviewer something concrete to discuss with you.
