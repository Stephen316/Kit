# CAD suites absent from historical audit sources

A newer audit harness can select a source revision that predates its CAD suites. Requiring the new selection patterns without an absence check rejects that historical roster before tests execute.

Use the existing manual-audit exception only when the required suite path is absent at the exact audited Git revision. An existing suite with zero collected cases remains a failure, as do missing suites on merge-group and push candidates.

See the [selection repair](../../../Changes/Ci/Testing/HistoricalCadSuiteSelection.md) and [review finding](https://github.com/TryUniCAD/Kit/pull/397#pullrequestreview-6104879462).
