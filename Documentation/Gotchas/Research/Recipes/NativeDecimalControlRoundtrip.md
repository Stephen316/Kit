# Native decimal conversion can change an edit control

Python JSON preserves a binary64 edit such as `10.754728078500001`.
The native harness first parses that token as `System.Decimal`.
Its `NumberValue` helper calls `Convert.ToDouble`, which produces `10.7547280785` on the measured .NET Framework runtime.
The serialized native observation therefore fails the existing exact edit check.
This can happen before any CAD operation.
Rounding only the baseline parameters does not prevent arithmetic edit generation from restoring extra digits.

Select fresh controls whose compiled baselines and edits survive the complete numeric boundary exactly.
Keep exact verification unchanged.
The refill selector uses bounded binary fractions and rejects unsafe decimal intermediates.
Use `CheckRefill.py --numeric-boundary` to verify the real framework path without opening CAD.

See the [finding and retained process evidence](../../../../re/automation/Acceptance/RefillPrecision/Finding.md)
and [change entry](../../../Changes/Research/Recipes/RefillRoundtripControls.md).
