# Run formatting from the task checkout

## Expectation

An explicit file argument from the shared checkout appears to select a nested worktree document for formatting.

## Observed behavior

The shared checkout's scratch-directory ignore rule can exclude the nested path.
The formatter exits successfully without formatting those files.

## Workaround

Set the formatter's working directory to the isolated task checkout.
Pass repository-relative document paths there.
Inspect the resulting diff and regenerate planning views after formatting their source registers.
