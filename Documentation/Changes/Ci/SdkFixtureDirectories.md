# SDK fixture directories

The InputAlias, JsonIntake and SupportOwner SDK workers create their own
temporary directories instead of accepting a writable directory from argv.
Invoke each existing Python module without a directory argument. The full
scenario runs inside the directory context and cleanup failures remain visible.
Public SDK behavior, production paths, CLI coverage and all file, alias, refusal,
stream and output-preservation assertions are unchanged.

The three real SDK process integration cases passed in 12.37 seconds using
the locked development extra. Black and steering pass for all six edited files.
The original SARIF for candidate 05cd38960177f938ab995d0a3156f3b271f8c873
traces all 58 blocking findings to those three argv sources. Current-head CI
and fresh candidate CodeQL remain pending; this is not native CAD acceptance.
See the [worker-directory gotcha](../../Gotchas/Ci/Fixtures/WorkerOwnedDirectories.md).
