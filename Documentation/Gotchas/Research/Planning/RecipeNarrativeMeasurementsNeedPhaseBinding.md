# Recipe measurement narratives need explicit phase binding

## Expectation

A reviewed measurement definition with a quantity and tolerance may look directly executable for every case and lifecycle phase.

## Actual behavior

The [revised recipe drafts](../../../../re/solidworks/RecipeDrafts20261217/Drafts/) mix source comparisons, examples, case expressions, multiple quantities and lifecycle phases in prose. Some structured reviewer suggestions do not supply an expected value or phase, and a numeric example is not a general expectation. The properties family also stores scope-keyed measurement definitions under `_meta`, not inside each scope. See the generated [gaps](../../../../re/solidworks/RecipeDrafts20261217/Measurements/Gaps.json).

## Workaround

Extract only unambiguous, source-bound checks, retain the unconverted requirements and do not interpret a passing partial comparison as recipe or native acceptance. Reconcile the remaining observations with their cases, phases and independent controls before making them executable.
