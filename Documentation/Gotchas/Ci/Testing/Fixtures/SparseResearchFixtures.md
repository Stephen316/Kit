# Sparse research checkouts need shared fixtures

## Expectation

Selecting `tests/Research/` appears sufficient to run a research integration test.

## Actual behavior

The repository defines shared fixture aliases in `tests/conftest.py`.
An isolated sparse checkout omitted that file and stopped before archive reads because `TmpPath` was unavailable.
The attempted `sparse-checkout add --no-cone` recovery was also rejected by the installed Git command.

## Workaround

Include the unchanged root fixtures and their Python dependencies in the private sparse checkout.
The additive sparse command inherits its configured mode.
Keep setup failures separate from completed archive validation.
The [decoder metadata change](../../../../Changes/Conversion/Solidworks/Readers/Metadata/AbsentTerminationMetadata.md) records the affected integration boundary.
