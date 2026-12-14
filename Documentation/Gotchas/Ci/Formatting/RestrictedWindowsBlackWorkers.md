# Black worker processes can stall in the restricted Windows shell

## Expectation

Formatting two explicit Python files should finish promptly.

## Observed behavior

Two task-local `python -m black` invocations remained active without output in the restricted Windows execution environment.
The process inventory identified only formatter command lines for the two task files.
The underlying startup failure was not established.

## Workaround

Stop only the verified task-owned formatter processes.
Invoke Black separately for each file.
Both single-file commands completed, and the changed files were formatted without changing repository formatter policy.
