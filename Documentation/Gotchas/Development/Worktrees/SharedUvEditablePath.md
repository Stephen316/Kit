# A shared uv project can import another editable checkout

Expectation: a test launched from a worktree imports that worktree's SDK. Actual behavior: `uv run --project OTHER_CHECKOUT` uses the other project's environment and editable installation while retaining the test working directory. The embedded assembly regression therefore imported `Kit-pr405-queue-security-20261130/src` while testing files under the PR 404 checkout and reproduced the old filter failure.

Use the task checkout's own environment, or explicitly select its `src` and `Cli` paths through `PYTHONPATH` when sharing pinned dependencies. Verify imported source identity before interpreting regression results. Do not count a passing test of another checkout as evidence for the current revision.
