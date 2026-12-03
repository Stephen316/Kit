# The Fusion revolve journal starts with its active head table

## Expectation

The leading serialized geometry table appears to describe the earliest feature state in the journal.

## Actual behavior

For the measured unequal-axis revolution sources, the leading table already contains the result solid. The separately materialized rollback predecessor contains only the ASM header. Counting the leading result as predecessor geometry reports a solid before the feature creates it.

## Workaround

Resolve the current state from the journal metadata and materialize the actual predecessor separately. Compare the leading table, the active solid and the saved solid through their own trim and sheet roles. See the [revolution proof](../../../../../re/Fusion/UnequalAxisReaderProof20261201/README.md).
