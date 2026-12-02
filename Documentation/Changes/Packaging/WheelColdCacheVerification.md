# Cold-cache wheel verification

The wheel smoke now resolves declared runtime dependencies during installation instead of requiring a prepopulated offline registry cache. Its metadata check still permits exactly `defusedxml==0.7.1`; artifact inspection, isolated Python execution, external-hook blocking and native runtime exclusions remain unchanged. The wheel build retains its existing offline mode.

The installed-wheel process case selects a new empty uv cache after building the artifact. This makes cache independence part of the existing complete-suite case rather than relying on the developer machine's cached registry metadata. No new workflow or runner is introduced.

Candidate `bb11c59e9bf5a699e61f0477bf284a33f6c9cbaf` failed both the [wheel runtime](https://github.com/TryUniCAD/Kit/actions/runs/46810096393/job/143218203753) and [deferred import](https://github.com/TryUniCAD/Kit/actions/runs/46810096393/job/143218203622) setup because the exact XML dependency was unavailable to the offline resolver. Their actual runtime isolation assertions were never reached.

Both existing process cases passed with uv 0.12.5 and CPython 3.14.6 in 12.73 seconds. Their exact tested harness bytes match committed repair `cb5f4493201fd294f620c077e6753b9fc24dc1dc`; [source hashes and run details](WheelColdCacheVerification.json) retain the pre-commit worktree base and earlier missing-fixture attempts. Black, steering, Mypy and Pyright pass both changed Python files. Fresh hosted checks, review and complete merge-group acceptance remain required. See the [cache gotcha](../../Gotchas/Packaging/Wheels/WheelRegistryMetadataCache.md). No new native CAD acceptance is claimed.
